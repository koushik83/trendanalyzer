"""
NALCO 200 DMA Strategy with 3% Threshold + 6% Interest
=======================================================
- Buy when price closes 3% ABOVE 200 DMA
- Sell when price closes 3% BELOW 200 DMA
- Earn 6% p.a. on idle cash (compounded daily)

This reduces whipsaws significantly compared to simple crossover.
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000  # Rs 10 Lakh
ANNUAL_INTEREST_RATE = 0.06  # 6% p.a. on idle cash
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
THRESHOLD = 0.03  # 3% threshold

# === LOAD DATA ===
print("Loading data...")
df = pd.read_csv('nalco_close_volume.csv')
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date').reset_index(drop=True)

# === CALCULATE 200 DMA ===
df['DMA_200'] = df['Close'].rolling(window=200).mean()

# === RUN STRATEGY ===
print("Running 3% threshold strategy...")

capital = INITIAL_CAPITAL
position = 0
trades = []
in_position = False
entry_price = 0
total_interest = 0
last_date = df.loc[200, 'Date']

for i in range(200, len(df)):
    date = df.loc[i, 'Date']
    close = df.loc[i, 'Close']
    dma = df.loc[i, 'DMA_200']

    # If out of market, earn interest
    if not in_position:
        days_passed = (date - last_date).days
        interest = capital * DAILY_RATE * days_passed
        capital += interest
        total_interest += interest

    last_date = date

    # BUY: Price closes 3% ABOVE 200 DMA
    if not in_position and close > dma * (1 + THRESHOLD):
        shares = int(capital / close)
        position = shares
        entry_price = close
        in_position = True
        trades.append({
            'Date': date,
            'Action': 'BUY',
            'Price': close,
            'DMA': dma,
            'Pct_Above_DMA': (close / dma - 1) * 100,
            'Shares': shares,
            'Capital': capital
        })

    # SELL: Price closes 3% BELOW 200 DMA
    elif in_position and close < dma * (1 - THRESHOLD):
        sale_value = position * close
        pnl = sale_value - (position * entry_price)
        pnl_pct = (close - entry_price) / entry_price * 100
        capital = sale_value
        trades.append({
            'Date': date,
            'Action': 'SELL',
            'Price': close,
            'DMA': dma,
            'Pct_Above_DMA': (close / dma - 1) * 100,
            'Shares': position,
            'Capital': capital,
            'PnL': pnl,
            'PnL_Pct': pnl_pct
        })
        position = 0
        in_position = False

# Final position if still holding
if position > 0:
    final_price = df['Close'].iloc[-1]
    final_value = position * final_price
    pnl = final_value - (position * entry_price)
    pnl_pct = (final_price - entry_price) / entry_price * 100
    capital = final_value
    trades.append({
        'Date': df['Date'].iloc[-1],
        'Action': 'HOLD',
        'Price': final_price,
        'DMA': df['DMA_200'].iloc[-1],
        'Pct_Above_DMA': (final_price / df['DMA_200'].iloc[-1] - 1) * 100,
        'Shares': position,
        'Capital': capital,
        'PnL': pnl,
        'PnL_Pct': pnl_pct
    })

# === BUY & HOLD COMPARISON ===
start_idx = 200
buy_hold_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
buy_hold_final = buy_hold_shares * df['Close'].iloc[-1]

# === PRINT RESULTS ===
print()
print('=' * 75)
print('NALCO 200 DMA + 3% THRESHOLD STRATEGY')
print('=' * 75)
print(f'Initial Capital: Rs {INITIAL_CAPITAL:,}')
print(f'Buy Rule: Price > 200 DMA + 3%')
print(f'Sell Rule: Price < 200 DMA - 3%')
print(f'Interest: {ANNUAL_INTEREST_RATE * 100}% p.a. on idle cash')
print(f'Period: {df["Date"].iloc[200].strftime("%Y-%m-%d")} to {df["Date"].iloc[-1].strftime("%Y-%m-%d")}')
print()

print('--- TRADE LOG ---')
print(f'{"Date":<12} {"Action":<5} {"Price":>8} {"DMA":>8} {"% vs DMA":>9} {"Capital":>14}')
print('-' * 65)
for t in trades:
    print(f'{t["Date"].strftime("%Y-%m-%d"):<12} {t["Action"]:<5} {t["Price"]:>8.2f} {t["DMA"]:>8.2f} {t["Pct_Above_DMA"]:>+8.1f}% {t["Capital"]:>14,.0f}')

# Trade statistics
buy_trades = [t for t in trades if t['Action'] == 'BUY']
sell_trades = [t for t in trades if t['Action'] in ['SELL', 'HOLD']]
winners = [t for t in sell_trades if t.get('PnL', 0) > 0]
losers = [t for t in sell_trades if t.get('PnL', 0) < 0]

print()
print('--- TRADE STATISTICS ---')
print(f'Total Trades: {len(buy_trades)}')
print(f'Winners: {len(winners)} ({len(winners)/len(sell_trades)*100:.0f}%)')
print(f'Losers: {len(losers)} ({len(losers)/len(sell_trades)*100:.0f}%)')
if winners:
    print(f'Avg Win: {np.mean([t["PnL_Pct"] for t in winners]):.1f}%')
if losers:
    print(f'Avg Loss: {np.mean([t["PnL_Pct"] for t in losers]):.1f}%')

print()
print('=' * 75)
print('FINAL RESULTS')
print('=' * 75)
print(f'{"Strategy":<40} {"Final Value":>15} {"Return":>12}')
print('-' * 70)
print(f'{"200 DMA + 3% Threshold + 6% Interest":<40} Rs {capital:>12,.0f} {((capital/INITIAL_CAPITAL)-1)*100:>11.1f}%')
print(f'{"Buy & Hold":<40} Rs {buy_hold_final:>12,.0f} {((buy_hold_final/INITIAL_CAPITAL)-1)*100:>11.1f}%')
print()
print(f'Interest earned while out: Rs {total_interest:,.0f}')
print(f'Strategy vs Buy & Hold: {((capital/buy_hold_final)-1)*100:+.1f}%')
print()

# Save trades to CSV
trades_df = pd.DataFrame(trades)
trades_df.to_csv('nalco_3pct_trades.csv', index=False)
print('Trade log saved to: nalco_3pct_trades.csv')
