"""
NIFTY METAL INDEX - DEEP DIVE ANALYSIS
======================================
Looking at each trade to understand WHEN the strategy got in/out
and whether it made sensible decisions.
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
df_all = pd.read_csv('metal_stocks_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])

df = df_all[df_all['Symbol'] == 'NIFTY_METAL'].copy()
df = df.sort_values('Date').reset_index(drop=True)

# Calculate indicators
df['DMA_200'] = df['Close'].rolling(window=200).mean()
df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)

# === RUN STRATEGY WITH DETAILED TRACKING ===
start_idx = 200
capital = INITIAL_CAPITAL
position = 0
in_position = False
entry_price = 0
entry_date = None
entry_idx = None
last_date = df.loc[start_idx, 'Date']

trades = []
equity_curve = []
bh_equity_curve = []

bh_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])

for i in range(start_idx, len(df)):
    date = df.loc[i, 'Date']
    close = df.loc[i, 'Close']
    dma = df.loc[i, 'DMA_200']
    slope = df.loc[i, 'slope']

    # Track B&H equity
    bh_equity_curve.append({'date': date, 'equity': bh_shares * close})

    if pd.isna(slope) or pd.isna(dma):
        if in_position:
            equity_curve.append({'date': date, 'equity': position * close, 'status': 'IN'})
        else:
            equity_curve.append({'date': date, 'equity': capital, 'status': 'OUT'})
        last_date = date
        continue

    # Interest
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
            entry_idx = i
            in_position = True

            # Find what happened before this buy (context)
            lookback_60 = df.loc[max(start_idx, i-60):i, 'Close']
            recent_low = lookback_60.min()
            recent_high = lookback_60.max()
            pct_from_low = (close - recent_low) / recent_low * 100

            trades.append({
                'action': 'BUY',
                'date': date,
                'price': close,
                'dma': dma,
                'pct_above_dma': (close / dma - 1) * 100,
                'slope': slope * 100,
                'capital_deployed': capital,
                'context': f'Price {pct_from_low:.0f}% above 60-day low'
            })
            capital = 0

    # SELL
    elif in_position:
        sell_reason = None
        if close < dma:
            sell_reason = 'Price below 200 DMA'
        elif slope < -SLOPE_THRESHOLD:
            sell_reason = 'Slope turned negative'

        if sell_reason:
            pnl = (close - entry_price) / entry_price * 100
            days_held = (date - entry_date).days

            # What was the max gain during this trade?
            trade_prices = df.loc[entry_idx:i, 'Close']
            max_price = trade_prices.max()
            max_gain = (max_price - entry_price) / entry_price * 100
            drawdown_from_peak = (close - max_price) / max_price * 100

            capital = position * close
            trades.append({
                'action': 'SELL',
                'date': date,
                'price': close,
                'dma': dma,
                'pct_above_dma': (close / dma - 1) * 100,
                'slope': slope * 100,
                'pnl_pct': pnl,
                'days_held': days_held,
                'reason': sell_reason,
                'max_gain_during_trade': max_gain,
                'gave_back': drawdown_from_peak if pnl > 0 else 0,
                'capital_after': capital
            })
            position = 0
            in_position = False

    # Track equity
    if in_position:
        equity_curve.append({'date': date, 'equity': position * close, 'status': 'IN'})
    else:
        equity_curve.append({'date': date, 'equity': capital, 'status': 'OUT'})

# Final position
if in_position:
    final_price = df['Close'].iloc[-1]
    pnl = (final_price - entry_price) / entry_price * 100
    days_held = (df['Date'].iloc[-1] - entry_date).days
    capital = position * final_price
    trades.append({
        'action': 'HOLD',
        'date': df['Date'].iloc[-1],
        'price': final_price,
        'pnl_pct': pnl,
        'days_held': days_held,
        'reason': 'Still holding',
        'capital_after': capital
    })

# === PRINT RESULTS ===
print()
print('=' * 100)
print('NIFTY METAL INDEX - TRADE BY TRADE ANALYSIS')
print('=' * 100)
print(f'Period: {df["Date"].iloc[start_idx].strftime("%Y-%m-%d")} to {df["Date"].iloc[-1].strftime("%Y-%m-%d")}')
print(f'Strategy: 200 DMA + {SLOPE_THRESHOLD*100:.1f}% slope filter (10-day lookback)')
print()

print('=' * 100)
print('DETAILED TRADE LOG')
print('=' * 100)

trade_num = 0
for t in trades:
    if t['action'] == 'BUY':
        trade_num += 1
        print(f'\n--- TRADE #{trade_num} ---')
        print(f'BUY:  {t["date"].strftime("%Y-%m-%d")} @ {t["price"]:.2f}')
        print(f'      DMA: {t["dma"]:.2f} ({t["pct_above_dma"]:+.1f}% above)')
        print(f'      Slope: {t["slope"]:.2f}%')
        print(f'      {t["context"]}')

    elif t['action'] in ['SELL', 'HOLD']:
        print(f'{t["action"]}: {t["date"].strftime("%Y-%m-%d")} @ {t["price"]:.2f}')
        print(f'      PnL: {t["pnl_pct"]:+.1f}% | Held: {t["days_held"]} days')
        print(f'      Reason: {t["reason"]}')
        if 'max_gain_during_trade' in t and t.get('pnl_pct', 0) > 0:
            print(f'      Peak gain was {t["max_gain_during_trade"]:.1f}%, gave back {abs(t.get("gave_back", 0)):.1f}%')

# Summary stats
buy_trades = [t for t in trades if t['action'] == 'BUY']
sell_trades = [t for t in trades if t['action'] in ['SELL', 'HOLD']]
winners = [t for t in sell_trades if t.get('pnl_pct', 0) > 0]
losers = [t for t in sell_trades if t.get('pnl_pct', 0) <= 0]

print()
print('=' * 100)
print('TRADE SUMMARY')
print('=' * 100)
print(f'Total trades: {len(buy_trades)}')
print(f'Winners: {len(winners)} | Losers: {len(losers)}')
print(f'Win rate: {len(winners)/len(sell_trades)*100:.0f}%')
if winners:
    print(f'Average win: +{np.mean([t["pnl_pct"] for t in winners]):.1f}%')
if losers:
    print(f'Average loss: {np.mean([t["pnl_pct"] for t in losers]):.1f}%')
print(f'Average holding period: {np.mean([t["days_held"] for t in sell_trades]):.0f} days')

# Calculate time in/out of market
equity_df = pd.DataFrame(equity_curve)
days_in = len(equity_df[equity_df['status'] == 'IN'])
days_out = len(equity_df[equity_df['status'] == 'OUT'])
print(f'\nTime in market: {days_in} days ({days_in/(days_in+days_out)*100:.0f}%)')
print(f'Time out of market: {days_out} days ({days_out/(days_in+days_out)*100:.0f}%)')

# === KEY EVENTS ANALYSIS ===
print()
print('=' * 100)
print('KEY MARKET EVENTS - DID STRATEGY PROTECT YOU?')
print('=' * 100)

# Define major crash periods for metals
events = [
    ('2018 Trade War', '2018-03-01', '2018-10-31'),
    ('COVID Crash', '2020-01-15', '2020-03-31'),
    ('2022 Correction', '2022-04-01', '2022-06-30'),
]

for event_name, start, end in events:
    start_dt = pd.to_datetime(start)
    end_dt = pd.to_datetime(end)

    # Get index performance during this period
    period_df = df[(df['Date'] >= start_dt) & (df['Date'] <= end_dt)]
    if len(period_df) < 2:
        continue

    index_start = period_df['Close'].iloc[0]
    index_low = period_df['Close'].min()
    index_end = period_df['Close'].iloc[-1]
    index_drawdown = (index_low - index_start) / index_start * 100

    # Was strategy in or out during this period?
    equity_period = equity_df[(equity_df['date'] >= start_dt) & (equity_df['date'] <= end_dt)]
    if len(equity_period) == 0:
        continue

    pct_in_market = (equity_period['status'] == 'IN').sum() / len(equity_period) * 100

    # Strategy performance during this period
    strat_start = equity_period['equity'].iloc[0]
    strat_low = equity_period['equity'].min()
    strat_drawdown = (strat_low - strat_start) / strat_start * 100

    print(f'\n{event_name}:')
    print(f'  Index dropped: {index_drawdown:.1f}%')
    print(f'  Strategy in market: {pct_in_market:.0f}% of time')
    print(f'  Strategy drawdown: {strat_drawdown:.1f}%')
    print(f'  Protection: {"YES - avoided most of crash" if strat_drawdown > index_drawdown * 0.5 else "PARTIAL" if strat_drawdown > index_drawdown * 0.8 else "NO"}')

# Final comparison
print()
print('=' * 100)
print('FINAL COMPARISON')
print('=' * 100)
bh_final = bh_shares * df['Close'].iloc[-1]
strat_final = capital

bh_equity_df = pd.DataFrame(bh_equity_curve)
bh_max_dd = ((bh_equity_df['equity'] - bh_equity_df['equity'].expanding().max()) / bh_equity_df['equity'].expanding().max()).min() * 100
strat_max_dd = ((equity_df['equity'] - equity_df['equity'].expanding().max()) / equity_df['equity'].expanding().max()).min() * 100

print(f'{"Metric":<25} {"Buy & Hold":>15} {"Strategy":>15}')
print('-' * 60)
print(f'{"Final Value":<25} Rs {bh_final:>12,.0f} Rs {strat_final:>12,.0f}')
print(f'{"Total Return":<25} {(bh_final/INITIAL_CAPITAL-1)*100:>14.0f}% {(strat_final/INITIAL_CAPITAL-1)*100:>14.0f}%')
print(f'{"Max Drawdown":<25} {bh_max_dd:>14.1f}% {strat_max_dd:>14.1f}%')
print(f'{"Return/Drawdown":<25} {abs((bh_final/INITIAL_CAPITAL-1)*100/bh_max_dd):>14.1f}x {abs((strat_final/INITIAL_CAPITAL-1)*100/strat_max_dd):>14.1f}x')
print(f'{"Time in Market":<25} {"100%":>15} {days_in/(days_in+days_out)*100:>14.0f}%')
