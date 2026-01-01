"""
CONCENTRATED SECTOR MOMENTUM ROTATION
=====================================
Key changes from previous version:
1. Only hold TOP 3 sectors by momentum (not all active)
2. Rank sectors by: slope strength + distance above 200 DMA
3. Monthly rebalancing (less churn)
4. More aggressive position sizing
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
SLOPE_LOOKBACK = 10
SLOPE_THRESHOLD = 0.004  # 0.4% minimum slope to consider
MAX_POSITIONS = 3  # Concentrate in top 3 only
REBALANCE_FREQ = 'M'  # Monthly

SECTORS_TO_USE = [
    'NIFTY_AUTO',
    'NIFTY_METAL',
    'NIFTY_PHARMA',
    'NIFTY_REALTY',
    'NIFTY_PSU_BANK',
    'NIFTY_INFRA',
    'NIFTY_IT',
]

# === LOAD DATA ===
print("Loading sector data...")
df_all = pd.read_csv('sector_indices_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])
df_all = df_all[df_all['Symbol'].isin(SECTORS_TO_USE)]

# Prepare each sector
sector_data = {}
for symbol in SECTORS_TO_USE:
    df = df_all[df_all['Symbol'] == symbol].copy()
    df = df.sort_values('Date').reset_index(drop=True)
    df['DMA_200'] = df['Close'].rolling(window=200).mean()
    df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)
    df['pct_above_dma'] = (df['Close'] / df['DMA_200'] - 1) * 100
    df['momentum_score'] = df['slope'] * 100 + df['pct_above_dma'] / 10  # Combined score
    df.set_index('Date', inplace=True)
    sector_data[symbol] = df

# Get common dates
all_dates = set(sector_data[SECTORS_TO_USE[0]].index)
for symbol in SECTORS_TO_USE[1:]:
    all_dates = all_dates.intersection(set(sector_data[symbol].index))

all_dates = sorted(list(all_dates))
start_date = all_dates[0]
valid_dates = [d for d in all_dates if (d - start_date).days >= 200]

# Monthly rebalance dates
rebalance_dates = pd.to_datetime(valid_dates).to_period('M').unique()
rebalance_dates = [pd.Timestamp(str(p) + '-01') for p in rebalance_dates]
rebalance_dates = [d for d in valid_dates if any(d.year == rd.year and d.month == rd.month and d.day <= 7 for rd in rebalance_dates)]
# Get first trading day of each month
monthly_first = {}
for d in valid_dates:
    key = (d.year, d.month)
    if key not in monthly_first:
        monthly_first[key] = d
rebalance_dates = list(monthly_first.values())

print(f"Trading period: {valid_dates[0].strftime('%Y-%m-%d')} to {valid_dates[-1].strftime('%Y-%m-%d')}")
print(f"Rebalance dates: {len(rebalance_dates)} (monthly)")
print()

# === RANKING FUNCTION ===
def rank_sectors(date):
    """Return ranked list of sectors with valid signals, sorted by momentum score"""
    rankings = []

    for symbol in SECTORS_TO_USE:
        if date not in sector_data[symbol].index:
            continue

        row = sector_data[symbol].loc[date]
        close = row['Close']
        dma = row['DMA_200']
        slope = row['slope']
        score = row['momentum_score']

        if pd.isna(dma) or pd.isna(slope):
            continue

        # Must pass basic filter: above DMA and positive slope
        if close > dma and slope > SLOPE_THRESHOLD:
            rankings.append({
                'symbol': symbol,
                'score': score,
                'slope': slope * 100,
                'pct_above_dma': (close / dma - 1) * 100,
                'price': close
            })

    # Sort by momentum score
    rankings = sorted(rankings, key=lambda x: x['score'], reverse=True)
    return rankings

# === RUN BACKTEST ===
print("Running concentrated momentum strategy...")

capital = INITIAL_CAPITAL
positions = {}  # {symbol: shares}
equity_curve = []
trades = []
monthly_allocations = []
last_date = valid_dates[0]

# Buy & Hold comparison
bh_shares = {}
for symbol in SECTORS_TO_USE:
    start_price = sector_data[symbol].loc[valid_dates[0], 'Close']
    bh_shares[symbol] = INITIAL_CAPITAL / len(SECTORS_TO_USE) / start_price

for date in valid_dates:
    # Calculate portfolio value
    portfolio_value = capital
    for symbol, shares in positions.items():
        current_price = sector_data[symbol].loc[date, 'Close']
        portfolio_value += shares * current_price

    # Earn interest on cash
    days_passed = (date - last_date).days
    if capital > 0 and days_passed > 0:
        interest = capital * DAILY_RATE * days_passed
        capital += interest

    last_date = date

    # Rebalance on monthly dates
    if date in rebalance_dates:
        rankings = rank_sectors(date)
        top_sectors = [r['symbol'] for r in rankings[:MAX_POSITIONS]]

        # Calculate current portfolio value
        total_value = capital
        for symbol, shares in positions.items():
            total_value += shares * sector_data[symbol].loc[date, 'Close']

        # Exit positions not in top sectors
        for symbol in list(positions.keys()):
            if symbol not in top_sectors:
                current_price = sector_data[symbol].loc[date, 'Close']
                sale_value = positions[symbol] * current_price
                capital += sale_value

                # Calculate PnL (need to track entry price)
                trades.append({
                    'date': date,
                    'action': 'SELL',
                    'sector': symbol,
                    'price': current_price,
                    'value': sale_value,
                    'reason': 'Dropped from top 3'
                })
                del positions[symbol]

        # Recalculate after exits
        total_value = capital
        for symbol, shares in positions.items():
            total_value += shares * sector_data[symbol].loc[date, 'Close']

        # Allocate equally to top sectors
        if top_sectors:
            target_per_sector = total_value / len(top_sectors)

            for symbol in top_sectors:
                current_price = sector_data[symbol].loc[date, 'Close']

                if symbol in positions:
                    current_value = positions[symbol] * current_price
                    diff = target_per_sector - current_value

                    if abs(diff) > total_value * 0.10:  # Rebalance if >10% off
                        if diff > 0 and capital >= diff:
                            new_shares = diff / current_price
                            positions[symbol] += new_shares
                            capital -= diff
                        elif diff < 0:
                            shares_to_sell = abs(diff) / current_price
                            positions[symbol] -= shares_to_sell
                            capital += abs(diff)
                else:
                    if capital >= target_per_sector * 0.9:
                        shares = target_per_sector / current_price
                        positions[symbol] = shares
                        capital -= shares * current_price

                        trades.append({
                            'date': date,
                            'action': 'BUY',
                            'sector': symbol,
                            'price': current_price,
                            'value': target_per_sector
                        })

        # Record allocation
        monthly_allocations.append({
            'date': date,
            'top_sectors': top_sectors,
            'rankings': rankings[:5],
            'portfolio_value': total_value
        })

    # Record equity
    equity_curve.append({
        'date': date,
        'portfolio_value': portfolio_value,
        'num_positions': len(positions),
        'sectors': list(positions.keys())
    })

# Final value
final_value = capital
for symbol, shares in positions.items():
    final_value += shares * sector_data[symbol].loc[valid_dates[-1], 'Close']

# Buy & Hold
bh_final = 0
for symbol in SECTORS_TO_USE:
    bh_final += bh_shares[symbol] * sector_data[symbol].loc[valid_dates[-1], 'Close']

# === METRICS ===
equity_df = pd.DataFrame(equity_curve)
equity_df.set_index('date', inplace=True)

rolling_max = equity_df['portfolio_value'].expanding().max()
drawdowns = (equity_df['portfolio_value'] - rolling_max) / rolling_max * 100
max_dd = drawdowns.min()

# B&H drawdown
bh_equity = []
for date in valid_dates:
    val = sum(bh_shares[s] * sector_data[s].loc[date, 'Close'] for s in SECTORS_TO_USE if date in sector_data[s].index)
    bh_equity.append(val)
bh_equity = pd.Series(bh_equity, index=valid_dates)
bh_max_dd = ((bh_equity - bh_equity.expanding().max()) / bh_equity.expanding().max()).min() * 100

# Time in market
time_in_market = (equity_df['num_positions'] > 0).sum() / len(equity_df) * 100

# === PRINT RESULTS ===
print()
print('=' * 100)
print('CONCENTRATED SECTOR MOMENTUM ROTATION - RESULTS')
print('=' * 100)
print(f'Strategy: Top {MAX_POSITIONS} sectors by momentum, monthly rebalance')
print(f'Period: {valid_dates[0].strftime("%Y-%m-%d")} to {valid_dates[-1].strftime("%Y-%m-%d")}')
print()

print('=' * 100)
print('PERFORMANCE COMPARISON')
print('=' * 100)
print(f'{"Metric":<30} {"Momentum Rotation":>20} {"Equal-Weight B&H":>20}')
print('-' * 75)
print(f'{"Initial Capital":<30} Rs {INITIAL_CAPITAL:>17,} Rs {INITIAL_CAPITAL:>17,}')
print(f'{"Final Value":<30} Rs {final_value:>17,.0f} Rs {bh_final:>17,.0f}')
print(f'{"Total Return":<30} {(final_value/INITIAL_CAPITAL-1)*100:>19.1f}% {(bh_final/INITIAL_CAPITAL-1)*100:>19.1f}%')
print(f'{"Max Drawdown":<30} {max_dd:>19.1f}% {bh_max_dd:>19.1f}%')
print(f'{"Return/Drawdown":<30} {abs((final_value/INITIAL_CAPITAL-1)*100/max_dd):>19.1f}x {abs((bh_final/INITIAL_CAPITAL-1)*100/bh_max_dd):>19.1f}x')
print(f'{"Time in Market":<30} {time_in_market:>19.0f}% {"100":>19}%')

# Yearly returns
equity_df['year'] = equity_df.index.year
yearly = equity_df.groupby('year')['portfolio_value'].agg(['first', 'last'])
yearly['return'] = (yearly['last'] / yearly['first'] - 1) * 100

print()
print('=' * 100)
print('YEARLY RETURNS')
print('=' * 100)
print(f'{"Year":<10} {"Rotation":>15} {"B&H":>15}')
print('-' * 45)

bh_yearly = bh_equity.to_frame('equity')
bh_yearly['year'] = bh_yearly.index.year
bh_yr = bh_yearly.groupby('year')['equity'].agg(['first', 'last'])
bh_yr['return'] = (bh_yr['last'] / bh_yr['first'] - 1) * 100

for year in yearly.index:
    rot_ret = yearly.loc[year, 'return']
    bh_ret = bh_yr.loc[year, 'return'] if year in bh_yr.index else 0
    winner = '<--' if rot_ret > bh_ret else ''
    print(f'{year:<10} {rot_ret:>+14.1f}% {bh_ret:>+14.1f}% {winner}')

print()
print('=' * 100)
print('ALLOCATION TIMELINE (Quarterly)')
print('=' * 100)

for alloc in monthly_allocations[::3]:
    sectors_str = ', '.join(alloc['top_sectors']) if alloc['top_sectors'] else 'CASH'
    print(f"{alloc['date'].strftime('%Y-%m')}: {sectors_str}")
    if alloc['rankings']:
        for r in alloc['rankings'][:3]:
            print(f"    {r['symbol']}: score={r['score']:.1f} (slope={r['slope']:.2f}%, above DMA={r['pct_above_dma']:.1f}%)")

print()
print('=' * 100)
print('FINAL VERDICT')
print('=' * 100)

return_diff = (final_value/INITIAL_CAPITAL-1)*100 - (bh_final/INITIAL_CAPITAL-1)*100
dd_saved = abs(bh_max_dd) - abs(max_dd)
risk_adj_improvement = abs((final_value/INITIAL_CAPITAL-1)*100/max_dd) - abs((bh_final/INITIAL_CAPITAL-1)*100/bh_max_dd)

print(f'Return Difference: {return_diff:+.1f}%')
print(f'Drawdown Saved: {dd_saved:.1f}%')
print(f'Risk-Adjusted Improvement: {risk_adj_improvement:+.1f}x')
print()

if return_diff > 0 and dd_saved > 0:
    print('VERDICT: MOMENTUM ROTATION BEATS B&H ON BOTH METRICS!')
elif return_diff > 0:
    print('VERDICT: MOMENTUM ROTATION GENERATES HIGHER RETURNS')
elif dd_saved > 10:
    print('VERDICT: MOMENTUM ROTATION PROVIDES BETTER RISK MANAGEMENT')
else:
    print('VERDICT: MIXED RESULTS - EVALUATE BASED ON YOUR RISK PREFERENCE')

# Calculate win rate
years_rotation_won = sum(1 for y in yearly.index if y in bh_yr.index and yearly.loc[y, 'return'] > bh_yr.loc[y, 'return'])
print(f'\nYears where rotation beat B&H: {years_rotation_won}/{len(yearly)}')
