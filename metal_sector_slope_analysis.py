"""
METAL SECTOR - 200 DMA + SLOPE FILTER ANALYSIS
===============================================
Testing if the slope strategy works across multiple metal stocks
or if NALCO was just curve fitting.

Key question: Does 0.3-0.5% slope threshold work across the sector?
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
SLOPE_LOOKBACK = 10

# Test the key thresholds we identified
SLOPE_THRESHOLDS = [0.0, 0.003, 0.004, 0.005, 0.006, 0.009, 0.010]

# === LOAD DATA ===
print("Loading metal stocks data...")
df_all = pd.read_csv('metal_stocks_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])

# Also load NALCO from original file
df_nalco = pd.read_csv('nalco_close_volume.csv')
df_nalco['Date'] = pd.to_datetime(df_nalco['Date'])
df_nalco['Symbol'] = 'NALCO'
df_nalco = df_nalco[['Date', 'Symbol', 'Close', 'Volume']]

# Combine
df_all = pd.concat([df_all, df_nalco], ignore_index=True)

symbols = df_all['Symbol'].unique()
print(f"Analyzing {len(symbols)} symbols: {', '.join(symbols)}")

def run_strategy(df, slope_threshold):
    """Run 200 DMA + slope strategy on a single stock"""
    df = df.sort_values('Date').reset_index(drop=True)
    df['DMA_200'] = df['Close'].rolling(window=200).mean()
    df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)

    capital = INITIAL_CAPITAL
    position = 0
    in_position = False
    entry_price = 0
    entry_date = None
    total_interest = 0

    start_idx = 200
    if start_idx >= len(df):
        return None

    last_date = df.loc[start_idx, 'Date']

    trades = []
    holding_days = []

    for i in range(start_idx, len(df)):
        date = df.loc[i, 'Date']
        close = df.loc[i, 'Close']
        dma = df.loc[i, 'DMA_200']
        slope = df.loc[i, 'slope']

        if pd.isna(slope) or pd.isna(dma):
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
            if shares > 0:
                position = shares
                entry_price = close
                entry_date = date
                in_position = True
                trades.append({'type': 'BUY', 'date': date, 'price': close})

        # SELL: Price below DMA OR slope turns negative enough
        elif in_position:
            if close < dma or slope < -slope_threshold:
                pnl_pct = (close - entry_price) / entry_price * 100
                days_held = (date - entry_date).days
                holding_days.append(days_held)
                capital = position * close
                position = 0
                in_position = False
                trades.append({'type': 'SELL', 'pnl_pct': pnl_pct, 'days_held': days_held})

    # Final position
    if position > 0:
        final_price = df['Close'].iloc[-1]
        pnl_pct = (final_price - entry_price) / entry_price * 100
        days_held = (df['Date'].iloc[-1] - entry_date).days
        holding_days.append(days_held)
        capital = position * final_price
        trades.append({'type': 'HOLD', 'pnl_pct': pnl_pct, 'days_held': days_held})

    # Buy & Hold comparison
    buy_hold_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
    buy_hold_final = buy_hold_shares * df['Close'].iloc[-1]
    buy_hold_return = (buy_hold_final / INITIAL_CAPITAL - 1) * 100

    # Stats
    sell_trades = [t for t in trades if t['type'] in ['SELL', 'HOLD']]
    winners = [t for t in sell_trades if t.get('pnl_pct', 0) > 0]
    losers = [t for t in sell_trades if t.get('pnl_pct', 0) <= 0]
    num_trades = len([t for t in trades if t['type'] == 'BUY'])

    return {
        'total_return': (capital / INITIAL_CAPITAL - 1) * 100,
        'buy_hold_return': buy_hold_return,
        'vs_buy_hold': (capital / buy_hold_final - 1) * 100 if buy_hold_final > 0 else 0,
        'num_trades': num_trades,
        'win_rate': (len(winners) / len(sell_trades) * 100) if sell_trades else 0,
        'avg_hold_days': np.mean(holding_days) if holding_days else 0,
    }

# === RUN ANALYSIS ===
results = {}

for symbol in symbols:
    df_stock = df_all[df_all['Symbol'] == symbol].copy()
    results[symbol] = {}

    for threshold in SLOPE_THRESHOLDS:
        result = run_strategy(df_stock, threshold)
        if result:
            results[symbol][threshold] = result

# === PRINT RESULTS ===
print()
print('=' * 120)
print('METAL SECTOR - 200 DMA + SLOPE FILTER ANALYSIS')
print('=' * 120)
print(f'Lookback: {SLOPE_LOOKBACK} days | Testing thresholds: {[f"{t*100:.1f}%" for t in SLOPE_THRESHOLDS]}')
print()

# Strategy Returns by Stock and Threshold
print('=' * 120)
print('STRATEGY RETURNS (%) BY STOCK AND SLOPE THRESHOLD')
print('=' * 120)
header = f'{"Stock":<12} {"B&H":>10}'
for t in SLOPE_THRESHOLDS:
    header += f' {t*100:>7.1f}%'
print(header)
print('-' * 120)

for symbol in symbols:
    if symbol not in results:
        continue
    bh = results[symbol].get(SLOPE_THRESHOLDS[0], {}).get('buy_hold_return', 0)
    row = f'{symbol:<12} {bh:>10.0f}'
    for t in SLOPE_THRESHOLDS:
        if t in results[symbol]:
            row += f' {results[symbol][t]["total_return"]:>8.0f}'
        else:
            row += f' {"--":>8}'
    print(row)

# vs Buy & Hold
print()
print('=' * 120)
print('STRATEGY vs BUY & HOLD (%) - Positive = Strategy Wins')
print('=' * 120)
header = f'{"Stock":<12}'
for t in SLOPE_THRESHOLDS:
    header += f' {t*100:>7.1f}%'
print(header)
print('-' * 120)

for symbol in symbols:
    if symbol not in results:
        continue
    row = f'{symbol:<12}'
    for t in SLOPE_THRESHOLDS:
        if t in results[symbol]:
            vs_bh = results[symbol][t]["vs_buy_hold"]
            marker = '+' if vs_bh > 0 else ''
            row += f' {marker}{vs_bh:>7.0f}'
        else:
            row += f' {"--":>8}'
    print(row)

# Trade counts
print()
print('=' * 120)
print('NUMBER OF TRADES BY STOCK AND THRESHOLD')
print('=' * 120)
header = f'{"Stock":<12}'
for t in SLOPE_THRESHOLDS:
    header += f' {t*100:>7.1f}%'
print(header)
print('-' * 120)

for symbol in symbols:
    if symbol not in results:
        continue
    row = f'{symbol:<12}'
    for t in SLOPE_THRESHOLDS:
        if t in results[symbol]:
            row += f' {results[symbol][t]["num_trades"]:>8}'
        else:
            row += f' {"--":>8}'
    print(row)

# Win rates
print()
print('=' * 120)
print('WIN RATE (%) BY STOCK AND THRESHOLD')
print('=' * 120)
header = f'{"Stock":<12}'
for t in SLOPE_THRESHOLDS:
    header += f' {t*100:>7.1f}%'
print(header)
print('-' * 120)

for symbol in symbols:
    if symbol not in results:
        continue
    row = f'{symbol:<12}'
    for t in SLOPE_THRESHOLDS:
        if t in results[symbol]:
            row += f' {results[symbol][t]["win_rate"]:>7.0f}%'
        else:
            row += f' {"--":>8}'
    print(row)

# === KEY ANALYSIS ===
print()
print('=' * 120)
print('KEY ANALYSIS: DOES THE STRATEGY WORK ACROSS METAL STOCKS?')
print('=' * 120)

# For each threshold, count how many stocks beat buy & hold
print()
print('Stocks that BEAT Buy & Hold at each threshold:')
print('-' * 60)
for t in SLOPE_THRESHOLDS:
    beats_bh = 0
    total = 0
    for symbol in symbols:
        if symbol in results and t in results[symbol]:
            total += 1
            if results[symbol][t]['vs_buy_hold'] > 0:
                beats_bh += 1
    pct = (beats_bh / total * 100) if total > 0 else 0
    bar = '#' * beats_bh
    print(f'{t*100:>5.1f}%: {beats_bh}/{total} ({pct:.0f}%) {bar}')

# Average outperformance by threshold
print()
print('Average Outperformance vs B&H by threshold:')
print('-' * 60)
for t in SLOPE_THRESHOLDS:
    outperfs = []
    for symbol in symbols:
        if symbol in results and t in results[symbol]:
            outperfs.append(results[symbol][t]['vs_buy_hold'])
    if outperfs:
        avg = np.mean(outperfs)
        marker = '+' if avg > 0 else ''
        bar_len = int(abs(avg) / 3)
        bar = '+' * bar_len if avg > 0 else '-' * bar_len
        print(f'{t*100:>5.1f}%: {marker}{avg:>6.1f}% {bar}')

# Find the most robust threshold
print()
print('=' * 120)
print('VERDICT: ROBUSTNESS CHECK')
print('=' * 120)

# Check 0.3-0.5% range specifically
target_thresholds = [0.003, 0.004, 0.005]
print(f'\nFocusing on 0.3-0.5% range (identified as robust for NALCO):')
print('-' * 60)

for t in target_thresholds:
    beats = []
    for symbol in symbols:
        if symbol in results and t in results[symbol]:
            vs_bh = results[symbol][t]['vs_buy_hold']
            beats.append((symbol, vs_bh))

    beats_sorted = sorted(beats, key=lambda x: x[1], reverse=True)
    winners = [b for b in beats if b[1] > 0]
    print(f'\n{t*100:.1f}% threshold: {len(winners)}/{len(beats)} stocks beat B&H')
    for symbol, vs_bh in beats_sorted:
        marker = '+' if vs_bh > 0 else ''
        print(f'  {symbol:<12}: {marker}{vs_bh:.1f}%')

# Final verdict
print()
print('=' * 120)
all_results_04 = [results[s][0.004]['vs_buy_hold'] for s in symbols if s in results and 0.004 in results[s]]
winners_04 = sum(1 for x in all_results_04 if x > 0)

if winners_04 >= len(all_results_04) * 0.7:
    print('VERDICT: STRATEGY WORKS ACROSS METAL SECTOR')
    print(f'At 0.4% threshold: {winners_04}/{len(all_results_04)} stocks beat Buy & Hold')
    print('This is NOT curve fitting - the edge is real across multiple stocks.')
elif winners_04 >= len(all_results_04) * 0.5:
    print('VERDICT: MIXED RESULTS')
    print(f'At 0.4% threshold: {winners_04}/{len(all_results_04)} stocks beat Buy & Hold')
    print('Strategy works for some stocks but not universally. Use with caution.')
else:
    print('VERDICT: LIKELY CURVE FITTING')
    print(f'At 0.4% threshold: {winners_04}/{len(all_results_04)} stocks beat Buy & Hold')
    print('NALCO results do not generalize to the broader metal sector.')
print('=' * 120)
