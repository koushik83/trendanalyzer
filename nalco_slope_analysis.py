"""
NALCO 200 DMA + Slope Filter Analysis
=====================================
Hypothesis: Adding a slope filter will:
- Reduce trades
- Ride trends longer
- Cut out whipsaws in sideways markets

We test:
- Different slope lookback periods (10, 20, 50 days)
- Different slope thresholds (0%, 0.5%, 1%, 2% over lookback)
- Combined with 0% price threshold (simple crossover, which performed best)
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365

# Slope lookback periods to test
SLOPE_LOOKBACKS = [10, 20, 50]

# Slope thresholds (% change over lookback period)
# 0 = just needs to be rising, higher = needs stronger uptrend
SLOPE_THRESHOLDS = [0.0, 0.005, 0.01, 0.02]  # 0%, 0.5%, 1%, 2%

# === LOAD DATA ===
df = pd.read_csv('nalco_close_volume.csv')
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date').reset_index(drop=True)
df['DMA_200'] = df['Close'].rolling(window=200).mean()

# Calculate slopes for different lookbacks
for lb in SLOPE_LOOKBACKS:
    df[f'slope_{lb}'] = (df['DMA_200'] - df['DMA_200'].shift(lb)) / df['DMA_200'].shift(lb)

# Buy & Hold baseline
start_idx = 200
buy_hold_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
buy_hold_final = buy_hold_shares * df['Close'].iloc[-1]
buy_hold_return = (buy_hold_final / INITIAL_CAPITAL - 1) * 100

def run_strategy(slope_lookback, slope_threshold, price_threshold=0.0):
    """
    Run strategy with slope filter.
    BUY: Price > DMA * (1 + price_threshold) AND slope > slope_threshold
    SELL: Price < DMA * (1 - price_threshold) OR slope < -slope_threshold
    """
    capital = INITIAL_CAPITAL
    position = 0
    in_position = False
    entry_price = 0
    entry_date = None
    total_interest = 0
    last_date = df.loc[200, 'Date']

    slope_col = f'slope_{slope_lookback}'

    trades = []
    holding_days = []

    for i in range(200, len(df)):
        date = df.loc[i, 'Date']
        close = df.loc[i, 'Close']
        dma = df.loc[i, 'DMA_200']
        slope = df.loc[i, slope_col]

        if pd.isna(slope):
            last_date = date
            continue

        # Interest on idle cash
        if not in_position:
            days_passed = (date - last_date).days
            interest = capital * DAILY_RATE * days_passed
            capital += interest
            total_interest += interest

        last_date = date

        # BUY: Price above DMA AND slope is positive enough
        if not in_position and close > dma * (1 + price_threshold) and slope > slope_threshold:
            shares = int(capital / close)
            position = shares
            entry_price = close
            entry_date = date
            in_position = True
            trades.append({
                'type': 'BUY',
                'date': date,
                'price': close,
                'slope': slope * 100
            })

        # SELL: Price below DMA OR slope turns negative enough
        elif in_position:
            sell_signal = close < dma * (1 - price_threshold) or slope < -slope_threshold

            if sell_signal:
                pnl_pct = (close - entry_price) / entry_price * 100
                days_held = (date - entry_date).days
                holding_days.append(days_held)

                capital = position * close
                position = 0
                in_position = False
                trades.append({
                    'type': 'SELL',
                    'date': date,
                    'price': close,
                    'pnl_pct': pnl_pct,
                    'days_held': days_held,
                    'slope': slope * 100
                })

    # Final position
    if position > 0:
        final_price = df['Close'].iloc[-1]
        pnl_pct = (final_price - entry_price) / entry_price * 100
        days_held = (df['Date'].iloc[-1] - entry_date).days
        holding_days.append(days_held)
        capital = position * final_price
        trades.append({
            'type': 'HOLD',
            'date': df['Date'].iloc[-1],
            'price': final_price,
            'pnl_pct': pnl_pct,
            'days_held': days_held
        })

    # Calculate stats
    sell_trades = [t for t in trades if t['type'] in ['SELL', 'HOLD']]
    winners = [t for t in sell_trades if t.get('pnl_pct', 0) > 0]
    losers = [t for t in sell_trades if t.get('pnl_pct', 0) <= 0]

    num_trades = len([t for t in trades if t['type'] == 'BUY'])

    return {
        'slope_lookback': slope_lookback,
        'slope_threshold': slope_threshold * 100,
        'final_capital': capital,
        'total_return': (capital / INITIAL_CAPITAL - 1) * 100,
        'interest_earned': total_interest,
        'num_trades': num_trades,
        'winners': len(winners),
        'losers': len(losers),
        'win_rate': (len(winners) / len(sell_trades) * 100) if sell_trades else 0,
        'avg_win': np.mean([t['pnl_pct'] for t in winners]) if winners else 0,
        'avg_loss': np.mean([t['pnl_pct'] for t in losers]) if losers else 0,
        'avg_hold_days': np.mean(holding_days) if holding_days else 0,
        'max_hold_days': max(holding_days) if holding_days else 0,
        'vs_buy_hold': (capital / buy_hold_final - 1) * 100,
        'trades': trades
    }

# === RUN BASELINE (no slope filter) ===
baseline = run_strategy(slope_lookback=20, slope_threshold=-999)  # -999 = always passes
baseline['slope_lookback'] = 'None'
baseline['slope_threshold'] = 'None'

# === RUN ALL COMBINATIONS ===
results = []
for lb in SLOPE_LOOKBACKS:
    for st in SLOPE_THRESHOLDS:
        results.append(run_strategy(lb, st))

# === PRINT RESULTS ===
print()
print('=' * 100)
print('NALCO 200 DMA + SLOPE FILTER ANALYSIS')
print('=' * 100)
print(f'Period: {df["Date"].iloc[200].strftime("%Y-%m-%d")} to {df["Date"].iloc[-1].strftime("%Y-%m-%d")}')
print(f'Initial Capital: Rs {INITIAL_CAPITAL:,}')
print()
print('Hypothesis: Slope filter reduces trades and lets us ride trends longer')
print()

print('=' * 100)
print('BASELINE COMPARISON')
print('=' * 100)
print(f'Buy & Hold: Rs {buy_hold_final:,.0f} ({buy_hold_return:.1f}%)')
print(f'Simple 200 DMA (no slope): Rs {baseline["final_capital"]:,.0f} ({baseline["total_return"]:.1f}%) - {baseline["num_trades"]} trades')
print()

print('=' * 100)
print('SLOPE FILTER RESULTS')
print('=' * 100)
print(f'{"Lookback":<10} {"Slope Thr":<10} {"Return":>10} {"vs B&H":>10} {"Trades":>8} {"Win Rate":>10} {"Avg Hold":>10}')
print('-' * 100)

for r in results:
    print(f'{r["slope_lookback"]:<10} {r["slope_threshold"]:.1f}%{"":<6} {r["total_return"]:>9.1f}% {r["vs_buy_hold"]:>+9.1f}% {r["num_trades"]:>8} {r["win_rate"]:>9.0f}% {r["avg_hold_days"]:>9.0f}d')

print()
print('=' * 100)
print('TRADE QUALITY ANALYSIS')
print('=' * 100)
print(f'{"Lookback":<10} {"Slope Thr":<10} {"Winners":>8} {"Losers":>8} {"Avg Win":>10} {"Avg Loss":>10} {"Max Hold":>10}')
print('-' * 100)

for r in results:
    print(f'{r["slope_lookback"]:<10} {r["slope_threshold"]:.1f}%{"":<6} {r["winners"]:>8} {r["losers"]:>8} {r["avg_win"]:>+9.1f}% {r["avg_loss"]:>+9.1f}% {r["max_hold_days"]:>9}d')

print()
print('=' * 100)
print('KEY INSIGHTS')
print('=' * 100)

# Find best by return
best_return = max(results, key=lambda x: x['total_return'])
# Find best by trade count (fewest trades with positive return)
profitable = [r for r in results if r['vs_buy_hold'] > 0]
if profitable:
    fewest_trades = min(profitable, key=lambda x: x['num_trades'])
else:
    fewest_trades = min(results, key=lambda x: x['num_trades'])

# Find longest average hold
longest_hold = max(results, key=lambda x: x['avg_hold_days'])

print(f'Best Return: Lookback={best_return["slope_lookback"]}, Threshold={best_return["slope_threshold"]:.1f}% -> {best_return["total_return"]:.1f}%')
print(f'Fewest Trades (profitable): Lookback={fewest_trades["slope_lookback"]}, Threshold={fewest_trades["slope_threshold"]:.1f}% -> {fewest_trades["num_trades"]} trades, {fewest_trades["total_return"]:.1f}%')
print(f'Longest Holds: Lookback={longest_hold["slope_lookback"]}, Threshold={longest_hold["slope_threshold"]:.1f}% -> {longest_hold["avg_hold_days"]:.0f} days avg')

print()

# Check if slope helps reduce trades while maintaining returns
baseline_trades = baseline['num_trades']
baseline_return = baseline['total_return']

print('Does slope filter help?')
print('-' * 50)
better_options = [r for r in results if r['num_trades'] < baseline_trades and r['total_return'] >= baseline_return * 0.9]
if better_options:
    print('YES - These configs have fewer trades with similar returns:')
    for r in better_options:
        reduction = (1 - r['num_trades'] / baseline_trades) * 100
        print(f'  Lookback={r["slope_lookback"]}, Threshold={r["slope_threshold"]:.1f}%: {r["num_trades"]} trades ({reduction:.0f}% fewer), {r["total_return"]:.1f}% return')
else:
    worse = [r for r in results if r['num_trades'] < baseline_trades]
    if worse:
        print('MIXED - Fewer trades but lower returns:')
        for r in sorted(worse, key=lambda x: x['total_return'], reverse=True)[:3]:
            print(f'  Lookback={r["slope_lookback"]}, Threshold={r["slope_threshold"]:.1f}%: {r["num_trades"]} trades, {r["total_return"]:.1f}% return')
    else:
        print('NO - Slope filter did not reduce trades meaningfully')

print()
print('=' * 100)
print('VERDICT')
print('=' * 100)

# Calculate if slope adds value
no_slope_return = baseline['total_return']
avg_slope_return = np.mean([r['total_return'] for r in results])
best_slope_return = best_return['total_return']

if best_slope_return > no_slope_return * 1.05:
    print('SLOPE ADDS VALUE - Best slope config beats no-slope by >5%')
elif best_slope_return > no_slope_return:
    print('MARGINAL BENEFIT - Slope slightly improves returns')
else:
    print('NO CLEAR BENEFIT - Slope filter does not improve returns')

# Check robustness
returns = [r['total_return'] for r in results]
cv = np.std(returns) / np.mean(returns) * 100
print(f'Coefficient of Variation across slope configs: {cv:.1f}%')
if cv > 25:
    print('HIGH VARIANCE - Results very sensitive to slope parameters (curve fitting risk)')
elif cv > 10:
    print('MODERATE VARIANCE - Some sensitivity to parameters')
else:
    print('LOW VARIANCE - Results robust across slope parameters')

print()

# Show trade log for best config
print('=' * 100)
print(f'TRADE LOG - Best Config (Lookback={best_return["slope_lookback"]}, Threshold={best_return["slope_threshold"]:.1f}%)')
print('=' * 100)
print(f'{"Date":<12} {"Action":<6} {"Price":>10} {"PnL":>10} {"Days Held":>10} {"Slope":>10}')
print('-' * 70)
for t in best_return['trades']:
    pnl = f'{t.get("pnl_pct", 0):+.1f}%' if 'pnl_pct' in t else '--'
    days = f'{t.get("days_held", 0)}d' if 'days_held' in t else '--'
    slope = f'{t.get("slope", 0):.2f}%' if 'slope' in t else '--'
    print(f'{t["date"].strftime("%Y-%m-%d"):<12} {t["type"]:<6} {t["price"]:>10.2f} {pnl:>10} {days:>10} {slope:>10}')
