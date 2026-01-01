"""
NALCO 200 DMA + Slope Filter - Fine Granularity Analysis
=========================================================
Testing finer slope thresholds: 0.0%, 0.1%, 0.2%, ... 1.5%
To find if there's a smooth curve or a cliff edge (curve fitting indicator)
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365

# Focus on 10-day lookback (best performer), test fine slope thresholds
SLOPE_LOOKBACK = 10
SLOPE_THRESHOLDS = [0.0, 0.001, 0.002, 0.003, 0.004, 0.005, 0.006, 0.007, 0.008, 0.009, 0.010, 0.011, 0.012, 0.013, 0.014, 0.015, 0.020, 0.025, 0.030]

# === LOAD DATA ===
df = pd.read_csv('nalco_close_volume.csv')
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date').reset_index(drop=True)
df['DMA_200'] = df['Close'].rolling(window=200).mean()
df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)

# Buy & Hold baseline
start_idx = 200
buy_hold_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
buy_hold_final = buy_hold_shares * df['Close'].iloc[-1]
buy_hold_return = (buy_hold_final / INITIAL_CAPITAL - 1) * 100

def run_strategy(slope_threshold):
    capital = INITIAL_CAPITAL
    position = 0
    in_position = False
    entry_price = 0
    entry_date = None
    total_interest = 0
    last_date = df.loc[200, 'Date']

    trades = []
    holding_days = []

    for i in range(200, len(df)):
        date = df.loc[i, 'Date']
        close = df.loc[i, 'Close']
        dma = df.loc[i, 'DMA_200']
        slope = df.loc[i, 'slope']

        if pd.isna(slope):
            last_date = date
            continue

        if not in_position:
            days_passed = (date - last_date).days
            interest = capital * DAILY_RATE * days_passed
            capital += interest
            total_interest += interest

        last_date = date

        # BUY: Price above DMA AND slope positive enough
        if not in_position and close > dma and slope > slope_threshold:
            shares = int(capital / close)
            position = shares
            entry_price = close
            entry_date = date
            in_position = True
            trades.append({'type': 'BUY', 'date': date, 'price': close, 'slope': slope})

        # SELL: Price below DMA OR slope turns negative enough
        elif in_position:
            if close < dma or slope < -slope_threshold:
                pnl_pct = (close - entry_price) / entry_price * 100
                days_held = (date - entry_date).days
                holding_days.append(days_held)
                capital = position * close
                position = 0
                in_position = False
                trades.append({'type': 'SELL', 'date': date, 'price': close, 'pnl_pct': pnl_pct, 'days_held': days_held})

    if position > 0:
        final_price = df['Close'].iloc[-1]
        pnl_pct = (final_price - entry_price) / entry_price * 100
        days_held = (df['Date'].iloc[-1] - entry_date).days
        holding_days.append(days_held)
        capital = position * final_price
        trades.append({'type': 'HOLD', 'pnl_pct': pnl_pct, 'days_held': days_held})

    sell_trades = [t for t in trades if t['type'] in ['SELL', 'HOLD']]
    winners = [t for t in sell_trades if t.get('pnl_pct', 0) > 0]
    losers = [t for t in sell_trades if t.get('pnl_pct', 0) <= 0]
    num_trades = len([t for t in trades if t['type'] == 'BUY'])

    return {
        'slope_threshold': slope_threshold * 100,
        'final_capital': capital,
        'total_return': (capital / INITIAL_CAPITAL - 1) * 100,
        'num_trades': num_trades,
        'winners': len(winners),
        'losers': len(losers),
        'win_rate': (len(winners) / len(sell_trades) * 100) if sell_trades else 0,
        'avg_win': np.mean([t['pnl_pct'] for t in winners]) if winners else 0,
        'avg_loss': np.mean([t['pnl_pct'] for t in losers]) if losers else 0,
        'avg_hold_days': np.mean(holding_days) if holding_days else 0,
        'vs_buy_hold': (capital / buy_hold_final - 1) * 100
    }

# === RUN ALL THRESHOLDS ===
results = []
for st in SLOPE_THRESHOLDS:
    results.append(run_strategy(st))

# === PRINT RESULTS ===
print()
print('=' * 95)
print(f'NALCO 200 DMA + SLOPE FILTER - FINE GRANULARITY (Lookback={SLOPE_LOOKBACK} days)')
print('=' * 95)
print(f'Buy & Hold: {buy_hold_return:.1f}%')
print()

print(f'{"Slope":<8} {"Return":>10} {"vs B&H":>10} {"Trades":>8} {"Win%":>8} {"AvgWin":>10} {"AvgLoss":>10} {"AvgHold":>10}')
print('-' * 95)

for r in results:
    print(f'{r["slope_threshold"]:>5.1f}%   {r["total_return"]:>9.1f}% {r["vs_buy_hold"]:>+9.1f}% {r["num_trades"]:>8} {r["win_rate"]:>7.0f}% {r["avg_win"]:>+9.1f}% {r["avg_loss"]:>+9.1f}% {r["avg_hold_days"]:>9.0f}d')

print()
print('=' * 95)
print('CURVE ANALYSIS')
print('=' * 95)

returns = [r['total_return'] for r in results]
thresholds = [r['slope_threshold'] for r in results]

# Find peak
best = max(results, key=lambda x: x['total_return'])
best_idx = results.index(best)

print(f'Peak: {best["slope_threshold"]:.1f}% slope -> {best["total_return"]:.1f}% return')
print()

# Check smoothness - look at differences between adjacent thresholds
print('Return changes between adjacent thresholds:')
print('-' * 50)
for i in range(1, len(results)):
    diff = results[i]['total_return'] - results[i-1]['total_return']
    arrow = '^' if diff > 0 else 'v' if diff < 0 else '='
    bar_len = min(abs(int(diff / 10)), 30)
    bar = '+' * bar_len if diff > 0 else '-' * bar_len
    print(f'{results[i-1]["slope_threshold"]:.1f}% -> {results[i]["slope_threshold"]:.1f}%: {diff:>+7.1f}% {bar}')

print()

# Calculate rolling volatility of returns
diffs = [abs(results[i]['total_return'] - results[i-1]['total_return']) for i in range(1, min(16, len(results)))]
avg_diff = np.mean(diffs)
max_diff = max(diffs)

print(f'Average change between 0.1% steps: {avg_diff:.1f}%')
print(f'Max change between 0.1% steps: {max_diff:.1f}%')

# Overall stats
cv = np.std(returns) / np.mean(returns) * 100

print()
print(f'Coefficient of Variation: {cv:.1f}%')

# Check for plateau (robustness indicator)
within_90_of_best = [r for r in results if r['total_return'] >= best['total_return'] * 0.9]
print(f'Configs within 90% of best: {len(within_90_of_best)} out of {len(results)}')

# List them
print('Robust range (within 90% of peak):')
for r in within_90_of_best:
    print(f'  {r["slope_threshold"]:.1f}%: {r["total_return"]:.1f}% ({r["num_trades"]} trades)')

print()
print('=' * 95)
print('VERDICT')
print('=' * 95)

if avg_diff < 50 and len(within_90_of_best) >= 5:
    print('SMOOTH CURVE - Results change gradually. Less likely to be curve fitting.')
    print('There is a ROBUST RANGE where multiple thresholds work similarly.')
elif avg_diff < 100 and len(within_90_of_best) >= 3:
    print('MODERATELY SMOOTH - Some sensitivity but not extreme cliff edges.')
else:
    print('CLIFF EDGES DETECTED - Results very sensitive to exact threshold. Curve fitting risk.')

# Visual representation
print()
print('Visual: Return by Slope Threshold')
print('-' * 60)
max_ret = max(returns)
for r in results:
    bar_len = int((r['total_return'] / max_ret) * 40)
    bar = '#' * bar_len
    marker = ' <-- BEST' if r['total_return'] == max_ret else ''
    print(f'{r["slope_threshold"]:>5.1f}%: {bar} {r["total_return"]:.0f}%{marker}')
