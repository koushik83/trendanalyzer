"""
MULTI-SECTOR TREND FOLLOWING ANALYSIS
=====================================
Testing 200 DMA + Slope strategy across all major Nifty sector indices.
Which sectors are suitable for trend following?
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
print("Loading sector indices data...")
df_all = pd.read_csv('sector_indices_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])

symbols = df_all['Symbol'].unique()
print(f"Analyzing {len(symbols)} sectors")

def calculate_max_drawdown(equity_curve):
    rolling_max = equity_curve.expanding().max()
    drawdowns = (equity_curve - rolling_max) / rolling_max * 100
    return drawdowns.min()

def run_strategy(df):
    """Run strategy and return comprehensive metrics"""
    df = df.sort_values('Date').reset_index(drop=True)
    df['DMA_200'] = df['Close'].rolling(window=200).mean()
    df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)

    start_idx = 200
    if start_idx >= len(df):
        return None

    # Buy & Hold
    bh_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
    bh_equity = []

    # Strategy
    capital = INITIAL_CAPITAL
    position = 0
    in_position = False
    entry_price = 0
    entry_date = None
    last_date = df.loc[start_idx, 'Date']

    strategy_equity = []
    dates = []
    trades = []
    days_in_market = 0

    for i in range(start_idx, len(df)):
        date = df.loc[i, 'Date']
        close = df.loc[i, 'Close']
        dma = df.loc[i, 'DMA_200']
        slope = df.loc[i, 'slope']

        bh_equity.append(bh_shares * close)
        dates.append(date)

        if pd.isna(slope) or pd.isna(dma):
            if in_position:
                strategy_equity.append(position * close)
                days_in_market += 1
            else:
                strategy_equity.append(capital)
            last_date = date
            continue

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
                entry_date = date
                in_position = True
                trades.append({'action': 'BUY', 'date': date, 'price': close})
                capital = 0

        # SELL
        elif in_position:
            if close < dma or slope < -SLOPE_THRESHOLD:
                pnl = (close - entry_price) / entry_price * 100
                days_held = (date - entry_date).days
                capital = position * close
                trades.append({'action': 'SELL', 'pnl': pnl, 'days': days_held})
                position = 0
                in_position = False

        if in_position:
            strategy_equity.append(position * close)
            days_in_market += 1
        else:
            strategy_equity.append(capital)

    # Final
    if in_position:
        final_price = df['Close'].iloc[-1]
        pnl = (final_price - entry_price) / entry_price * 100
        days_held = (df['Date'].iloc[-1] - entry_date).days
        capital = position * final_price
        trades.append({'action': 'HOLD', 'pnl': pnl, 'days': days_held})

    bh_equity = pd.Series(bh_equity)
    strat_equity = pd.Series(strategy_equity)

    # Calculate metrics
    bh_return = (bh_equity.iloc[-1] / INITIAL_CAPITAL - 1) * 100
    strat_return = (strat_equity.iloc[-1] / INITIAL_CAPITAL - 1) * 100
    bh_max_dd = calculate_max_drawdown(bh_equity)
    strat_max_dd = calculate_max_drawdown(strat_equity)

    sell_trades = [t for t in trades if t['action'] in ['SELL', 'HOLD']]
    winners = [t for t in sell_trades if t.get('pnl', 0) > 0]
    losers = [t for t in sell_trades if t.get('pnl', 0) <= 0]

    return {
        'bh_return': bh_return,
        'strat_return': strat_return,
        'bh_max_dd': bh_max_dd,
        'strat_max_dd': strat_max_dd,
        'dd_saved': abs(bh_max_dd) - abs(strat_max_dd),
        'return_diff': strat_return - bh_return,
        'num_trades': len([t for t in trades if t['action'] == 'BUY']),
        'win_rate': len(winners) / len(sell_trades) * 100 if sell_trades else 0,
        'avg_win': np.mean([t['pnl'] for t in winners]) if winners else 0,
        'avg_loss': np.mean([t['pnl'] for t in losers]) if losers else 0,
        'time_in_market': days_in_market / len(strategy_equity) * 100,
        'bh_risk_adj': abs(bh_return / bh_max_dd) if bh_max_dd != 0 else 0,
        'strat_risk_adj': abs(strat_return / strat_max_dd) if strat_max_dd != 0 else 0,
    }

# === RUN ANALYSIS ===
results = {}

for symbol in symbols:
    df_sector = df_all[df_all['Symbol'] == symbol].copy()
    result = run_strategy(df_sector)
    if result:
        results[symbol] = result

# === PRINT RESULTS ===
print()
print('=' * 120)
print('MULTI-SECTOR TREND FOLLOWING ANALYSIS')
print('=' * 120)
print(f'Strategy: 200 DMA + 0.4% slope filter (10-day lookback)')
print()

# Sort by drawdown saved
sorted_results = sorted(results.items(), key=lambda x: x[1]['dd_saved'], reverse=True)

print('=' * 120)
print('DRAWDOWN PROTECTION - THE KEY METRIC')
print('=' * 120)
print(f'{"Sector":<18} {"B&H DD":>10} {"Strat DD":>10} {"DD Saved":>10} {"Protected?":>12}')
print('-' * 70)
for symbol, r in sorted_results:
    protected = "YES" if r['dd_saved'] > 15 else "PARTIAL" if r['dd_saved'] > 5 else "NO"
    print(f'{symbol:<18} {r["bh_max_dd"]:>9.1f}% {r["strat_max_dd"]:>9.1f}% {r["dd_saved"]:>9.1f}% {protected:>12}')

print()
print('=' * 120)
print('RETURNS COMPARISON')
print('=' * 120)
print(f'{"Sector":<18} {"B&H Ret":>10} {"Strat Ret":>10} {"Diff":>10} {"Trades":>8} {"Win Rate":>10}')
print('-' * 90)
for symbol, r in sorted_results:
    print(f'{symbol:<18} {r["bh_return"]:>9.0f}% {r["strat_return"]:>9.0f}% {r["return_diff"]:>+9.0f}% {r["num_trades"]:>8} {r["win_rate"]:>9.0f}%')

print()
print('=' * 120)
print('RISK-ADJUSTED RETURNS (Return / Max Drawdown)')
print('=' * 120)
print(f'{"Sector":<18} {"B&H Risk-Adj":>15} {"Strat Risk-Adj":>15} {"Improvement":>15}')
print('-' * 70)
for symbol, r in sorted_results:
    improvement = r['strat_risk_adj'] - r['bh_risk_adj']
    better = "BETTER" if improvement > 0 else "WORSE"
    print(f'{symbol:<18} {r["bh_risk_adj"]:>14.1f}x {r["strat_risk_adj"]:>14.1f}x {improvement:>+13.1f}x ({better})')

print()
print('=' * 120)
print('TIME IN MARKET & TRADE QUALITY')
print('=' * 120)
print(f'{"Sector":<18} {"Time In":>10} {"Avg Win":>10} {"Avg Loss":>10} {"Win/Loss":>10}')
print('-' * 70)
for symbol, r in sorted_results:
    win_loss_ratio = abs(r['avg_win'] / r['avg_loss']) if r['avg_loss'] != 0 else 0
    print(f'{symbol:<18} {r["time_in_market"]:>9.0f}% {r["avg_win"]:>+9.1f}% {r["avg_loss"]:>+9.1f}% {win_loss_ratio:>9.1f}x')

# === VERDICT ===
print()
print('=' * 120)
print('SECTOR SUITABILITY VERDICT')
print('=' * 120)

# Categorize sectors
excellent = []
good = []
marginal = []
not_suitable = []

for symbol, r in results.items():
    # Criteria: DD saved > 15%, risk-adj improvement > 0, or beats B&H
    if r['dd_saved'] > 20 and r['strat_risk_adj'] > r['bh_risk_adj']:
        excellent.append((symbol, r))
    elif r['dd_saved'] > 10 and r['strat_risk_adj'] >= r['bh_risk_adj'] * 0.9:
        good.append((symbol, r))
    elif r['dd_saved'] > 0:
        marginal.append((symbol, r))
    else:
        not_suitable.append((symbol, r))

print()
print('EXCELLENT for Trend Following (DD saved >20%, better risk-adjusted):')
for symbol, r in excellent:
    print(f'  {symbol}: DD saved {r["dd_saved"]:.0f}%, Risk-adj {r["bh_risk_adj"]:.1f}x -> {r["strat_risk_adj"]:.1f}x')

print()
print('GOOD for Trend Following (DD saved >10%, similar risk-adjusted):')
for symbol, r in good:
    print(f'  {symbol}: DD saved {r["dd_saved"]:.0f}%, Risk-adj {r["bh_risk_adj"]:.1f}x -> {r["strat_risk_adj"]:.1f}x')

print()
print('MARGINAL (Some drawdown protection, but trade-off may not be worth it):')
for symbol, r in marginal:
    print(f'  {symbol}: DD saved {r["dd_saved"]:.0f}%, Risk-adj {r["bh_risk_adj"]:.1f}x -> {r["strat_risk_adj"]:.1f}x')

print()
print('NOT SUITABLE (Strategy does not help or makes things worse):')
for symbol, r in not_suitable:
    print(f'  {symbol}: DD saved {r["dd_saved"]:.0f}%, Risk-adj {r["bh_risk_adj"]:.1f}x -> {r["strat_risk_adj"]:.1f}x')

# Summary
print()
print('=' * 120)
print('FINAL SUMMARY')
print('=' * 120)
print(f'Sectors where strategy WORKS: {len(excellent) + len(good)}/{len(results)}')
print(f'Sectors with meaningful drawdown protection: {len([r for r in results.values() if r["dd_saved"] > 10])}/{len(results)}')
print(f'Sectors with better risk-adjusted returns: {len([r for r in results.values() if r["strat_risk_adj"] > r["bh_risk_adj"]])}/{len(results)}')
