"""
METAL SECTOR - DRAWDOWN & TREND QUALITY ANALYSIS
=================================================
Two key questions:
1. Which stocks actually TREND? (trend-following needs trends)
2. Does the strategy reduce DRAWDOWNS? (risk management > raw returns)
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
SLOPE_LOOKBACK = 10
SLOPE_THRESHOLD = 0.004  # 0.4%

# === LOAD DATA ===
print("Loading data...")
df_all = pd.read_csv('metal_stocks_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])

df_nalco = pd.read_csv('nalco_close_volume.csv')
df_nalco['Date'] = pd.to_datetime(df_nalco['Date'])
df_nalco['Symbol'] = 'NALCO'
df_nalco = df_nalco[['Date', 'Symbol', 'Close', 'Volume']]
df_all = pd.concat([df_all, df_nalco], ignore_index=True)

symbols = df_all['Symbol'].unique()

def calculate_max_drawdown(equity_curve):
    """Calculate maximum drawdown from equity curve"""
    rolling_max = equity_curve.expanding().max()
    drawdowns = (equity_curve - rolling_max) / rolling_max * 100
    return drawdowns.min()

def calculate_trend_quality(df):
    """
    Measure how well a stock trends using:
    - Efficiency Ratio: |total move| / sum of |daily moves|
    - Higher = more trendy, lower = more choppy
    """
    df = df.sort_values('Date').reset_index(drop=True)

    total_move = abs(df['Close'].iloc[-1] - df['Close'].iloc[0])
    daily_moves = df['Close'].diff().abs().sum()

    efficiency = total_move / daily_moves if daily_moves > 0 else 0
    return efficiency

def run_strategy_with_equity(df):
    """Run strategy and return daily equity curve for drawdown calculation"""
    df = df.sort_values('Date').reset_index(drop=True)
    df['DMA_200'] = df['Close'].rolling(window=200).mean()
    df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)

    start_idx = 200
    if start_idx >= len(df):
        return None, None, None

    # Buy & Hold equity curve
    bh_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
    bh_equity = []

    # Strategy equity curve
    capital = INITIAL_CAPITAL
    position = 0
    in_position = False
    entry_price = 0
    last_date = df.loc[start_idx, 'Date']

    strategy_equity = []
    dates = []

    for i in range(start_idx, len(df)):
        date = df.loc[i, 'Date']
        close = df.loc[i, 'Close']
        dma = df.loc[i, 'DMA_200']
        slope = df.loc[i, 'slope']

        # Buy & Hold equity
        bh_equity.append(bh_shares * close)
        dates.append(date)

        if pd.isna(slope) or pd.isna(dma):
            if in_position:
                strategy_equity.append(position * close)
            else:
                strategy_equity.append(capital)
            last_date = date
            continue

        # Interest on idle cash
        if not in_position:
            days_passed = (date - last_date).days
            interest = capital * DAILY_RATE * days_passed
            capital += interest

        last_date = date

        # BUY
        if not in_position and close > dma and slope > SLOPE_THRESHOLD:
            shares = int(capital / close)
            if shares > 0:
                position = shares
                entry_price = close
                in_position = True
                capital = 0

        # SELL
        elif in_position:
            if close < dma or slope < -SLOPE_THRESHOLD:
                capital = position * close
                position = 0
                in_position = False

        # Record equity
        if in_position:
            strategy_equity.append(position * close)
        else:
            strategy_equity.append(capital)

    return pd.Series(bh_equity, index=dates), pd.Series(strategy_equity, index=dates), df

# === ANALYZE EACH STOCK ===
results = []

for symbol in symbols:
    df_stock = df_all[df_all['Symbol'] == symbol].copy()

    bh_equity, strat_equity, processed_df = run_strategy_with_equity(df_stock)

    if bh_equity is None:
        continue

    # Calculate metrics
    bh_return = (bh_equity.iloc[-1] / INITIAL_CAPITAL - 1) * 100
    strat_return = (strat_equity.iloc[-1] / INITIAL_CAPITAL - 1) * 100

    bh_max_dd = calculate_max_drawdown(bh_equity)
    strat_max_dd = calculate_max_drawdown(strat_equity)

    trend_quality = calculate_trend_quality(df_stock)

    # Count how many days in market
    in_market_days = (strat_equity > strat_equity.shift(1)).sum()  # Rough proxy

    results.append({
        'symbol': symbol,
        'bh_return': bh_return,
        'strat_return': strat_return,
        'vs_bh': strat_return - bh_return,
        'bh_max_dd': bh_max_dd,
        'strat_max_dd': strat_max_dd,
        'dd_improvement': bh_max_dd - strat_max_dd,  # Positive = strategy had smaller drawdown
        'trend_quality': trend_quality,
    })

# Sort by trend quality
results = sorted(results, key=lambda x: x['trend_quality'], reverse=True)

# === PRINT RESULTS ===
print()
print('=' * 110)
print('METAL SECTOR - DRAWDOWN & TREND QUALITY ANALYSIS')
print('=' * 110)
print()

print('=' * 110)
print('TREND QUALITY (Higher = stock trends better, lower = choppy)')
print('=' * 110)
print(f'{"Stock":<12} {"Trend Score":>12} {"Assessment":<20}')
print('-' * 50)
for r in results:
    if r['trend_quality'] > 0.15:
        assessment = "STRONG TREND"
    elif r['trend_quality'] > 0.10:
        assessment = "MODERATE TREND"
    elif r['trend_quality'] > 0.05:
        assessment = "WEAK TREND"
    else:
        assessment = "CHOPPY/SIDEWAYS"
    print(f'{r["symbol"]:<12} {r["trend_quality"]:>12.3f} {assessment:<20}')

print()
print('=' * 110)
print('DRAWDOWN COMPARISON - THIS IS WHAT MATTERS')
print('=' * 110)
print(f'{"Stock":<12} {"B&H MaxDD":>12} {"Strat MaxDD":>12} {"DD Reduced":>12} {"Better?":>10}')
print('-' * 70)
for r in results:
    better = "YES" if r['strat_max_dd'] > r['bh_max_dd'] else "NO"  # Less negative = better
    improvement = r['dd_improvement']
    print(f'{r["symbol"]:<12} {r["bh_max_dd"]:>11.1f}% {r["strat_max_dd"]:>11.1f}% {improvement:>+11.1f}% {better:>10}')

print()
print('=' * 110)
print('RETURN vs DRAWDOWN TRADE-OFF')
print('=' * 110)
print(f'{"Stock":<12} {"B&H Ret":>10} {"Strat Ret":>10} {"Ret Diff":>10} {"B&H DD":>10} {"Strat DD":>10} {"DD Saved":>10}')
print('-' * 110)
for r in results:
    print(f'{r["symbol"]:<12} {r["bh_return"]:>9.0f}% {r["strat_return"]:>9.0f}% {r["vs_bh"]:>+9.0f}% {r["bh_max_dd"]:>9.1f}% {r["strat_max_dd"]:>9.1f}% {r["dd_improvement"]:>+9.1f}%')

print()
print('=' * 110)
print('KEY INSIGHTS')
print('=' * 110)

# Stocks where strategy reduced drawdown significantly
dd_improved = [r for r in results if r['dd_improvement'] > 10]
print(f'\nStocks where strategy REDUCED drawdown by >10%:')
for r in dd_improved:
    print(f'  {r["symbol"]}: B&H DD {r["bh_max_dd"]:.1f}% -> Strategy DD {r["strat_max_dd"]:.1f}% (saved {r["dd_improvement"]:.1f}%)')

# Correlation between trend quality and strategy success
print(f'\nTrend Quality vs Strategy Performance:')
print('-' * 60)
high_trend = [r for r in results if r['trend_quality'] > 0.10]
low_trend = [r for r in results if r['trend_quality'] <= 0.10]

if high_trend:
    avg_outperf_high = np.mean([r['vs_bh'] for r in high_trend])
    avg_dd_improve_high = np.mean([r['dd_improvement'] for r in high_trend])
    print(f'High-trend stocks: Avg return vs B&H: {avg_outperf_high:+.1f}%, Avg DD improvement: {avg_dd_improve_high:+.1f}%')

if low_trend:
    avg_outperf_low = np.mean([r['vs_bh'] for r in low_trend])
    avg_dd_improve_low = np.mean([r['dd_improvement'] for r in low_trend])
    print(f'Low-trend stocks:  Avg return vs B&H: {avg_outperf_low:+.1f}%, Avg DD improvement: {avg_dd_improve_low:+.1f}%')

print()
print('=' * 110)
print('REVISED VERDICT')
print('=' * 110)

# Count stocks where drawdown was reduced
dd_wins = sum(1 for r in results if r['dd_improvement'] > 0)
total = len(results)

print(f'\nDrawdown reduced in {dd_wins}/{total} stocks')

avg_dd_improvement = np.mean([r['dd_improvement'] for r in results])
avg_return_diff = np.mean([r['vs_bh'] for r in results])

print(f'Average drawdown improvement: {avg_dd_improvement:+.1f}%')
print(f'Average return difference: {avg_return_diff:+.1f}%')

if avg_dd_improvement > 10 and avg_return_diff > -20:
    print('\nVERDICT: STRATEGY HAS VALUE FOR RISK MANAGEMENT')
    print('You give up some return but significantly reduce drawdowns.')
    print('This is a valid trade-off for many investors.')
elif avg_dd_improvement > 0:
    print('\nVERDICT: MARGINAL RISK BENEFIT')
    print('Slight improvement in drawdowns, but may not be worth the complexity.')
else:
    print('\nVERDICT: NO CLEAR BENEFIT')
    print('Strategy does not improve risk profile enough to justify it.')

# NALCO specific
nalco = [r for r in results if r['symbol'] == 'NALCO'][0]
print(f'\nNALCO specifically:')
print(f'  Trend quality: {nalco["trend_quality"]:.3f} ({"HIGH" if nalco["trend_quality"] > 0.10 else "LOW"})')
print(f'  Return: B&H {nalco["bh_return"]:.0f}% vs Strategy {nalco["strat_return"]:.0f}% ({nalco["vs_bh"]:+.0f}%)')
print(f'  Drawdown: B&H {nalco["bh_max_dd"]:.1f}% vs Strategy {nalco["strat_max_dd"]:.1f}% (saved {nalco["dd_improvement"]:.1f}%)')
