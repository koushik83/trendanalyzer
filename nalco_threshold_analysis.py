"""
NALCO 200 DMA Threshold Robustness Analysis
============================================
Tests 0%, 1%, 2%, 3%, 4%, 5% thresholds to check for curve fitting.
If results are similar across thresholds = robust strategy
If only one threshold works = likely curve fitting
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
THRESHOLDS = [0.00, 0.01, 0.02, 0.03, 0.04, 0.05]

# === LOAD DATA ===
df = pd.read_csv('nalco_close_volume.csv')
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date').reset_index(drop=True)
df['DMA_200'] = df['Close'].rolling(window=200).mean()

# Buy & Hold baseline
start_idx = 200
buy_hold_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
buy_hold_final = buy_hold_shares * df['Close'].iloc[-1]
buy_hold_return = (buy_hold_final / INITIAL_CAPITAL - 1) * 100

def run_strategy(threshold):
    """Run 200 DMA strategy with given threshold"""
    capital = INITIAL_CAPITAL
    position = 0
    in_position = False
    entry_price = 0
    total_interest = 0
    last_date = df.loc[200, 'Date']

    trades = []
    winners = 0
    losers = 0
    total_win_pct = 0
    total_loss_pct = 0

    for i in range(200, len(df)):
        date = df.loc[i, 'Date']
        close = df.loc[i, 'Close']
        dma = df.loc[i, 'DMA_200']

        # Interest on idle cash
        if not in_position:
            days_passed = (date - last_date).days
            interest = capital * DAILY_RATE * days_passed
            capital += interest
            total_interest += interest

        last_date = date

        # BUY signal
        if not in_position and close > dma * (1 + threshold):
            shares = int(capital / close)
            position = shares
            entry_price = close
            in_position = True
            trades.append({'type': 'BUY', 'price': close, 'date': date})

        # SELL signal
        elif in_position and close < dma * (1 - threshold):
            pnl_pct = (close - entry_price) / entry_price * 100
            if pnl_pct > 0:
                winners += 1
                total_win_pct += pnl_pct
            else:
                losers += 1
                total_loss_pct += pnl_pct

            capital = position * close
            position = 0
            in_position = False
            trades.append({'type': 'SELL', 'price': close, 'date': date, 'pnl_pct': pnl_pct})

    # Final position
    if position > 0:
        final_price = df['Close'].iloc[-1]
        pnl_pct = (final_price - entry_price) / entry_price * 100
        if pnl_pct > 0:
            winners += 1
            total_win_pct += pnl_pct
        else:
            losers += 1
            total_loss_pct += pnl_pct
        capital = position * final_price
        trades.append({'type': 'HOLD', 'price': final_price, 'pnl_pct': pnl_pct})

    num_trades = len([t for t in trades if t['type'] == 'BUY'])
    total_trades = winners + losers

    return {
        'threshold': threshold * 100,
        'final_capital': capital,
        'total_return': (capital / INITIAL_CAPITAL - 1) * 100,
        'interest_earned': total_interest,
        'num_trades': num_trades,
        'winners': winners,
        'losers': losers,
        'win_rate': (winners / total_trades * 100) if total_trades > 0 else 0,
        'avg_win': (total_win_pct / winners) if winners > 0 else 0,
        'avg_loss': (total_loss_pct / losers) if losers > 0 else 0,
        'vs_buy_hold': (capital / buy_hold_final - 1) * 100
    }

# === RUN ALL THRESHOLDS ===
results = []
for t in THRESHOLDS:
    results.append(run_strategy(t))

# === PRINT RESULTS ===
print()
print('=' * 90)
print('NALCO 200 DMA THRESHOLD ROBUSTNESS ANALYSIS')
print('=' * 90)
print(f'Period: {df["Date"].iloc[200].strftime("%Y-%m-%d")} to {df["Date"].iloc[-1].strftime("%Y-%m-%d")}')
print(f'Initial Capital: Rs {INITIAL_CAPITAL:,}')
print(f'Interest on idle cash: 6% p.a.')
print()

print('=' * 90)
print('RETURNS COMPARISON')
print('=' * 90)
print(f'{"Threshold":<12} {"Final Value":>15} {"Return":>10} {"vs B&H":>10} {"Interest":>12}')
print('-' * 90)
print(f'{"Buy & Hold":<12} Rs {buy_hold_final:>12,.0f} {buy_hold_return:>9.1f}% {"--":>10} {"--":>12}')
print('-' * 90)
for r in results:
    print(f'{r["threshold"]:.0f}%{"":<10} Rs {r["final_capital"]:>12,.0f} {r["total_return"]:>9.1f}% {r["vs_buy_hold"]:>+9.1f}% Rs {r["interest_earned"]:>9,.0f}')

print()
print('=' * 90)
print('TRADE STATISTICS')
print('=' * 90)
print(f'{"Threshold":<12} {"Trades":>8} {"Winners":>10} {"Losers":>10} {"Win Rate":>10} {"Avg Win":>10} {"Avg Loss":>10}')
print('-' * 90)
for r in results:
    print(f'{r["threshold"]:.0f}%{"":<10} {r["num_trades"]:>8} {r["winners"]:>10} {r["losers"]:>10} {r["win_rate"]:>9.0f}% {r["avg_win"]:>+9.1f}% {r["avg_loss"]:>+9.1f}%')

print()
print('=' * 90)
print('CURVE FITTING ANALYSIS')
print('=' * 90)

returns = [r['total_return'] for r in results]
avg_return = np.mean(returns)
std_return = np.std(returns)
best = max(results, key=lambda x: x['total_return'])
worst = min(results, key=lambda x: x['total_return'])

print(f'Average Return across thresholds: {avg_return:.1f}%')
print(f'Std Dev of Returns: {std_return:.1f}%')
print(f'Best: {best["threshold"]:.0f}% threshold ({best["total_return"]:.1f}%)')
print(f'Worst: {worst["threshold"]:.0f}% threshold ({worst["total_return"]:.1f}%)')
print(f'Range: {best["total_return"] - worst["total_return"]:.1f}%')
print()

# Coefficient of variation (lower = more robust)
cv = (std_return / avg_return) * 100 if avg_return != 0 else 0
print(f'Coefficient of Variation: {cv:.1f}%')

if cv < 10:
    verdict = "ROBUST - Results consistent across thresholds. Low curve fitting risk."
elif cv < 25:
    verdict = "MODERATE - Some variation. Threshold choice matters but not extreme."
else:
    verdict = "HIGH CURVE FITTING RISK - Results vary significantly. Be cautious."

print(f'\nVERDICT: {verdict}')
print()

# Check if all beat buy & hold
all_beat_bh = all(r['vs_buy_hold'] > 0 for r in results)
print(f'All thresholds beat Buy & Hold: {"YES" if all_beat_bh else "NO"}')

# Check monotonic relationship
print()
print('Return progression (0% -> 5%):')
for r in results:
    bar = '█' * int(r['total_return'] / 10)
    print(f'  {r["threshold"]:>2.0f}%: {bar} {r["total_return"]:.1f}%')
