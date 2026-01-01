"""
NALCO 200 DMA Crossover Strategy with Interest on Idle Cash
============================================================
- Buy when price closes above 200 DMA
- Sell when price closes below 200 DMA
- Earn 6% p.a. on idle cash (compounded daily)
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000  # Rs 10 Lakh
ANNUAL_INTEREST_RATE = 0.06  # 6% p.a. on idle cash
DAILY_RATE = ANNUAL_INTEREST_RATE / 365

# === LOAD DATA ===
print("Loading data...")
df = pd.read_csv('nalco_close_volume.csv')
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date').reset_index(drop=True)

# === CALCULATE 200 DMA ===
df['DMA_200'] = df['Close'].rolling(window=200).mean()

# === RUN STRATEGY ===
print("Running strategy...")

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
    prev_close = df.loc[i-1, 'Close']
    prev_dma = df.loc[i-1, 'DMA_200']

    # If out of market, earn interest
    if not in_position:
        days_passed = (date - last_date).days
        interest = capital * DAILY_RATE * days_passed
        capital += interest
        total_interest += interest

    last_date = date

    # BUY: Price crosses above 200 DMA
    if not in_position and close > dma and prev_close <= prev_dma:
        shares = int(capital / close)
        position = shares
        entry_price = close
        in_position = True
        trades.append({
            'Date': date,
            'Action': 'BUY',
            'Price': close,
            'Shares': shares,
            'Capital': capital
        })

    # SELL: Price crosses below 200 DMA
    elif in_position and close < dma and prev_close >= prev_dma:
        sale_value = position * close
        pnl = sale_value - (position * entry_price)
        pnl_pct = (close - entry_price) / entry_price * 100
        capital = sale_value
        trades.append({
            'Date': date,
            'Action': 'SELL',
            'Price': close,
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
        'Shares': position,
        'Capital': capital,
        'PnL': pnl,
        'PnL_Pct': pnl_pct
    })

# === CALCULATE COMPARISONS ===

# Strategy without interest
capital_no_int = INITIAL_CAPITAL
position2 = 0
in_position2 = False

for i in range(200, len(df)):
    close = df.loc[i, 'Close']
    dma = df.loc[i, 'DMA_200']
    prev_close = df.loc[i-1, 'Close']
    prev_dma = df.loc[i-1, 'DMA_200']

    if not in_position2 and close > dma and prev_close <= prev_dma:
        shares2 = int(capital_no_int / close)
        position2 = shares2
        entry_price2 = close
        in_position2 = True
    elif in_position2 and close < dma and prev_close >= prev_dma:
        capital_no_int = position2 * close
        position2 = 0
        in_position2 = False

if position2 > 0:
    capital_no_int = position2 * df['Close'].iloc[-1]

# Buy and hold
start_idx = 200
buy_hold_shares = int(INITIAL_CAPITAL / df.loc[start_idx, 'Close'])
buy_hold_final = buy_hold_shares * df['Close'].iloc[-1]

# === PRINT RESULTS ===
print()
print('=' * 70)
print('NALCO 200 DMA STRATEGY - RESULTS')
print('=' * 70)
print(f'Initial Capital: Rs {INITIAL_CAPITAL:,}')
print(f'Interest Rate: {ANNUAL_INTEREST_RATE*100}% p.a. on idle cash')
print(f'Period: {df["Date"].iloc[200].strftime("%Y-%m-%d")} to {df["Date"].iloc[-1].strftime("%Y-%m-%d")}')
print()

print('--- TRADE LOG ---')
print(f'{"Date":<12} {"Action":<5} {"Price":>8} {"Shares":>8} {"Capital":>14}')
print('-' * 55)
for t in trades:
    print(f'{t["Date"].strftime("%Y-%m-%d"):<12} {t["Action"]:<5} {t["Price"]:>8.2f} {t["Shares"]:>8,} {t["Capital"]:>14,.0f}')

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
print('=' * 70)
print('COMPARISON')
print('=' * 70)
print(f'{"Strategy":<35} {"Final Value":>15} {"Return":>12}')
print('-' * 65)
print(f'{"200 DMA + 6% on idle cash":<35} Rs {capital:>12,.0f} {((capital/INITIAL_CAPITAL)-1)*100:>11.1f}%')
print(f'{"200 DMA (no interest)":<35} Rs {capital_no_int:>12,.0f} {((capital_no_int/INITIAL_CAPITAL)-1)*100:>11.1f}%')
print(f'{"Buy & Hold":<35} Rs {buy_hold_final:>12,.0f} {((buy_hold_final/INITIAL_CAPITAL)-1)*100:>11.1f}%')
print()
print(f'Interest earned while out: Rs {total_interest:,.0f}')
print(f'Boost from interest: Rs {capital - capital_no_int:,.0f} ({(capital - capital_no_int)/capital_no_int*100:.1f}%)')
print()

# Save trades to CSV
trades_df = pd.DataFrame(trades)
trades_df.to_csv('nalco_trades.csv', index=False)
print('Trade log saved to: nalco_trades.csv')
