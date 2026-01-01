"""
SECTOR ROTATION STRATEGY
========================
Uses 200 DMA + Slope filter across multiple cyclical sectors.
Rotates capital into sectors showing strength, exits when they weaken.

Approach:
- Equal weight across all sectors with active BUY signals
- Rebalance weekly (every Friday)
- When no sectors active, sit in cash earning 6% p.a.
"""

import pandas as pd
import numpy as np
from datetime import timedelta

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
SLOPE_LOOKBACK = 10
SLOPE_THRESHOLD = 0.004  # 0.4%
REBALANCE_DAY = 4  # Friday (0=Monday, 4=Friday)

# Sectors to include (the winners from our analysis)
SECTORS_TO_USE = [
    'NIFTY_AUTO',
    'NIFTY_METAL',
    'NIFTY_PHARMA',
    'NIFTY_REALTY',
    'NIFTY_PSU_BANK',
    'NIFTY_INFRA',
    'NIFTY_IT',  # Good sector
]

# === LOAD DATA ===
print("Loading sector data...")
df_all = pd.read_csv('sector_indices_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])

# Filter to sectors we want
df_all = df_all[df_all['Symbol'].isin(SECTORS_TO_USE)]

# Prepare each sector's data
sector_data = {}
for symbol in SECTORS_TO_USE:
    df = df_all[df_all['Symbol'] == symbol].copy()
    df = df.sort_values('Date').reset_index(drop=True)
    df['DMA_200'] = df['Close'].rolling(window=200).mean()
    df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)
    df.set_index('Date', inplace=True)
    sector_data[symbol] = df

# Get common date range (after 200 DMA is available)
all_dates = set(sector_data[SECTORS_TO_USE[0]].index)
for symbol in SECTORS_TO_USE[1:]:
    all_dates = all_dates.intersection(set(sector_data[symbol].index))

all_dates = sorted(list(all_dates))
start_date = all_dates[0]

# Skip first 200 days for DMA
valid_dates = [d for d in all_dates if (d - start_date).days >= 200]
print(f"Trading period: {valid_dates[0].strftime('%Y-%m-%d')} to {valid_dates[-1].strftime('%Y-%m-%d')}")
print(f"Sectors: {', '.join(SECTORS_TO_USE)}")
print()

# === GENERATE SIGNALS ===
def get_signal(df, date):
    """Return 1 for BUY signal, 0 for no position"""
    if date not in df.index:
        return 0

    row = df.loc[date]
    close = row['Close']
    dma = row['DMA_200']
    slope = row['slope']

    if pd.isna(dma) or pd.isna(slope):
        return 0

    if close > dma and slope > SLOPE_THRESHOLD:
        return 1
    return 0

# === RUN BACKTEST ===
print("Running backtest...")

capital = INITIAL_CAPITAL
positions = {}  # {symbol: {'shares': n, 'entry_price': p}}
equity_curve = []
allocation_history = []
trades = []
last_date = valid_dates[0]

# For comparison: individual sector buy & hold
bh_shares = {}
bh_start_prices = {}
for symbol in SECTORS_TO_USE:
    start_price = sector_data[symbol].loc[valid_dates[0], 'Close']
    bh_shares[symbol] = INITIAL_CAPITAL / len(SECTORS_TO_USE) / start_price
    bh_start_prices[symbol] = start_price

for date in valid_dates:
    # Get current signals for all sectors
    signals = {}
    for symbol in SECTORS_TO_USE:
        signals[symbol] = get_signal(sector_data[symbol], date)

    active_sectors = [s for s, sig in signals.items() if sig == 1]

    # Check if it's rebalance day (Friday) or first day
    is_rebalance_day = date.weekday() == REBALANCE_DAY or date == valid_dates[0]

    # Calculate current portfolio value
    portfolio_value = capital  # Cash portion
    for symbol, pos in positions.items():
        if date in sector_data[symbol].index:
            current_price = sector_data[symbol].loc[date, 'Close']
            portfolio_value += pos['shares'] * current_price

    # Earn interest on cash
    days_passed = (date - last_date).days
    if capital > 0 and days_passed > 0:
        interest = capital * DAILY_RATE * days_passed
        capital += interest
        portfolio_value += interest

    last_date = date

    # Rebalance on Fridays
    if is_rebalance_day:
        # First, close positions in sectors that lost signal
        for symbol in list(positions.keys()):
            if signals[symbol] == 0:
                current_price = sector_data[symbol].loc[date, 'Close']
                sale_value = positions[symbol]['shares'] * current_price
                pnl = (current_price - positions[symbol]['entry_price']) / positions[symbol]['entry_price'] * 100
                capital += sale_value

                trades.append({
                    'date': date,
                    'action': 'SELL',
                    'sector': symbol,
                    'price': current_price,
                    'pnl': pnl,
                    'reason': 'Signal lost'
                })
                del positions[symbol]

        # Recalculate portfolio value after sells
        portfolio_value = capital
        for symbol, pos in positions.items():
            current_price = sector_data[symbol].loc[date, 'Close']
            portfolio_value += pos['shares'] * current_price

        # Now allocate to active sectors
        if active_sectors:
            target_allocation = portfolio_value / len(active_sectors)

            for symbol in active_sectors:
                current_price = sector_data[symbol].loc[date, 'Close']

                if symbol in positions:
                    # Adjust existing position
                    current_value = positions[symbol]['shares'] * current_price
                    diff = target_allocation - current_value

                    if abs(diff) > portfolio_value * 0.05:  # Only rebalance if >5% difference
                        if diff > 0 and capital >= diff:
                            # Buy more
                            new_shares = diff / current_price
                            positions[symbol]['shares'] += new_shares
                            capital -= diff
                        elif diff < 0:
                            # Sell some
                            shares_to_sell = abs(diff) / current_price
                            positions[symbol]['shares'] -= shares_to_sell
                            capital += abs(diff)
                else:
                    # New position
                    if capital >= target_allocation * 0.95:
                        shares = target_allocation / current_price
                        positions[symbol] = {
                            'shares': shares,
                            'entry_price': current_price
                        }
                        capital -= shares * current_price

                        trades.append({
                            'date': date,
                            'action': 'BUY',
                            'sector': symbol,
                            'price': current_price,
                            'allocation': target_allocation
                        })

    # Record equity and allocation
    equity_curve.append({
        'date': date,
        'portfolio_value': portfolio_value,
        'cash': capital,
        'num_positions': len(positions),
        'active_sectors': ', '.join(active_sectors) if active_sectors else 'CASH'
    })

    if date.day == 1:  # Monthly snapshot
        allocation_history.append({
            'date': date,
            'sectors': list(positions.keys()),
            'num_active': len(active_sectors)
        })

# Final portfolio value
final_value = capital
for symbol, pos in positions.items():
    final_price = sector_data[symbol].loc[valid_dates[-1], 'Close']
    final_value += pos['shares'] * final_price

# Buy & Hold comparison (equal weight all sectors)
bh_final = 0
for symbol in SECTORS_TO_USE:
    final_price = sector_data[symbol].loc[valid_dates[-1], 'Close']
    bh_final += bh_shares[symbol] * final_price

# === CALCULATE METRICS ===
equity_df = pd.DataFrame(equity_curve)
equity_df.set_index('date', inplace=True)

# Max drawdown
rolling_max = equity_df['portfolio_value'].expanding().max()
drawdowns = (equity_df['portfolio_value'] - rolling_max) / rolling_max * 100
max_dd = drawdowns.min()

# Buy & Hold drawdown (simplified - use average of sector DDs)
bh_equity = []
for date in valid_dates:
    val = 0
    for symbol in SECTORS_TO_USE:
        if date in sector_data[symbol].index:
            val += bh_shares[symbol] * sector_data[symbol].loc[date, 'Close']
    bh_equity.append(val)

bh_equity = pd.Series(bh_equity, index=valid_dates)
bh_rolling_max = bh_equity.expanding().max()
bh_drawdowns = (bh_equity - bh_rolling_max) / bh_rolling_max * 100
bh_max_dd = bh_drawdowns.min()

# Time in market
time_in_market = (equity_df['num_positions'] > 0).sum() / len(equity_df) * 100

# === PRINT RESULTS ===
print()
print('=' * 100)
print('SECTOR ROTATION STRATEGY - RESULTS')
print('=' * 100)
print(f'Period: {valid_dates[0].strftime("%Y-%m-%d")} to {valid_dates[-1].strftime("%Y-%m-%d")}')
print(f'Sectors: {", ".join(SECTORS_TO_USE)}')
print(f'Rebalance: Weekly (Fridays)')
print()

print('=' * 100)
print('PERFORMANCE COMPARISON')
print('=' * 100)
print(f'{"Metric":<30} {"Rotation Strategy":>20} {"Equal-Weight B&H":>20}')
print('-' * 75)
print(f'{"Initial Capital":<30} Rs {INITIAL_CAPITAL:>17,} Rs {INITIAL_CAPITAL:>17,}')
print(f'{"Final Value":<30} Rs {final_value:>17,.0f} Rs {bh_final:>17,.0f}')
print(f'{"Total Return":<30} {(final_value/INITIAL_CAPITAL-1)*100:>19.1f}% {(bh_final/INITIAL_CAPITAL-1)*100:>19.1f}%')
print(f'{"Max Drawdown":<30} {max_dd:>19.1f}% {bh_max_dd:>19.1f}%')
print(f'{"Return/Drawdown":<30} {abs((final_value/INITIAL_CAPITAL-1)*100/max_dd):>19.1f}x {abs((bh_final/INITIAL_CAPITAL-1)*100/bh_max_dd):>19.1f}x')
print(f'{"Time in Market":<30} {time_in_market:>19.0f}% {"100":>19}%')

# Trade analysis
buy_trades = [t for t in trades if t['action'] == 'BUY']
sell_trades = [t for t in trades if t['action'] == 'SELL']
if sell_trades:
    winners = [t for t in sell_trades if t['pnl'] > 0]
    losers = [t for t in sell_trades if t['pnl'] <= 0]
    print()
    print(f'{"Total Trades":<30} {len(buy_trades):>20}')
    print(f'{"Winners/Losers":<30} {len(winners)}/{len(losers):>17}')
    print(f'{"Win Rate":<30} {len(winners)/len(sell_trades)*100:>19.0f}%')
    if winners:
        print(f'{"Average Win":<30} {np.mean([t["pnl"] for t in winners]):>+18.1f}%')
    if losers:
        print(f'{"Average Loss":<30} {np.mean([t["pnl"] for t in losers]):>+18.1f}%')

print()
print('=' * 100)
print('SECTOR ALLOCATION OVER TIME (Monthly Snapshots)')
print('=' * 100)

# Show allocation changes
prev_sectors = set()
for alloc in allocation_history[::3]:  # Every 3 months
    current = set(alloc['sectors'])
    added = current - prev_sectors
    removed = prev_sectors - current

    status = f"{alloc['date'].strftime('%Y-%m')}: {alloc['num_active']} sectors"
    if alloc['sectors']:
        status += f" - {', '.join(alloc['sectors'][:4])}"
        if len(alloc['sectors']) > 4:
            status += f" +{len(alloc['sectors'])-4} more"
    else:
        status += " - ALL CASH"
    print(status)
    prev_sectors = current

print()
print('=' * 100)
print('NOTABLE TRADES')
print('=' * 100)

# Show biggest wins and losses
if sell_trades:
    sorted_trades = sorted(sell_trades, key=lambda x: x['pnl'], reverse=True)

    print('\nBiggest Wins:')
    for t in sorted_trades[:5]:
        print(f"  {t['date'].strftime('%Y-%m-%d')} {t['sector']}: {t['pnl']:+.1f}%")

    print('\nBiggest Losses:')
    for t in sorted_trades[-5:]:
        print(f"  {t['date'].strftime('%Y-%m-%d')} {t['sector']}: {t['pnl']:+.1f}%")

print()
print('=' * 100)
print('YEARLY BREAKDOWN')
print('=' * 100)

# Calculate yearly returns
equity_df['year'] = equity_df.index.year
yearly_returns = equity_df.groupby('year')['portfolio_value'].agg(['first', 'last'])
yearly_returns['return'] = (yearly_returns['last'] / yearly_returns['first'] - 1) * 100

print(f'{"Year":<10} {"Return":>15}')
print('-' * 30)
for year, row in yearly_returns.iterrows():
    print(f'{year:<10} {row["return"]:>+14.1f}%')

print()
print('=' * 100)
print('DRAWDOWN ANALYSIS')
print('=' * 100)

# Find major drawdown periods
drawdown_periods = []
in_drawdown = False
dd_start = None

for date, dd in drawdowns.items():
    if dd < -10 and not in_drawdown:
        in_drawdown = True
        dd_start = date
    elif dd > -5 and in_drawdown:
        in_drawdown = False
        drawdown_periods.append({
            'start': dd_start,
            'end': date,
            'max_dd': drawdowns[dd_start:date].min()
        })

print(f'Number of drawdowns >10%: {len(drawdown_periods)}')
for period in drawdown_periods:
    print(f"  {period['start'].strftime('%Y-%m')} to {period['end'].strftime('%Y-%m')}: {period['max_dd']:.1f}%")

print()
print('=' * 100)
print('FINAL VERDICT')
print('=' * 100)

improvement = (final_value/INITIAL_CAPITAL-1)*100 - (bh_final/INITIAL_CAPITAL-1)*100
dd_saved = abs(bh_max_dd) - abs(max_dd)

print(f'Return vs Equal-Weight B&H: {improvement:+.1f}%')
print(f'Drawdown Saved: {dd_saved:.1f}%')
print(f'Risk-Adjusted Improvement: {abs((final_value/INITIAL_CAPITAL-1)*100/max_dd) - abs((bh_final/INITIAL_CAPITAL-1)*100/bh_max_dd):.1f}x')
print()

if improvement > 0 and dd_saved > 10:
    print('VERDICT: ROTATION STRATEGY WINS ON BOTH RETURN AND RISK')
elif dd_saved > 15:
    print('VERDICT: ROTATION STRATEGY WINS ON RISK MANAGEMENT')
elif improvement > 50:
    print('VERDICT: ROTATION STRATEGY WINS ON RETURNS')
else:
    print('VERDICT: MARGINAL BENEFIT - CONSIDER SIMPLER APPROACH')
