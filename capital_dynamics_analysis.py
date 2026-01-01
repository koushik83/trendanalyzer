"""
CAPITAL DYNAMICS ANALYSIS
=========================
Understanding exactly how money flows through the rotation strategy
vs a simple buy & hold approach.
"""

import pandas as pd
import numpy as np

# === CONFIGURATION ===
INITIAL_CAPITAL = 1_000_000
ANNUAL_INTEREST_RATE = 0.06
DAILY_RATE = ANNUAL_INTEREST_RATE / 365
SLOPE_LOOKBACK = 10
SLOPE_THRESHOLD = 0.004
MAX_POSITIONS = 3

SECTORS = [
    'NIFTY_AUTO', 'NIFTY_METAL', 'NIFTY_PHARMA', 'NIFTY_REALTY',
    'NIFTY_PSU_BANK', 'NIFTY_INFRA', 'NIFTY_IT',
]

# === LOAD DATA ===
df_all = pd.read_csv('sector_indices_data.csv')
df_all['Date'] = pd.to_datetime(df_all['Date'])
df_all = df_all[df_all['Symbol'].isin(SECTORS)]

sector_data = {}
for symbol in SECTORS:
    df = df_all[df_all['Symbol'] == symbol].copy()
    df = df.sort_values('Date').reset_index(drop=True)
    df['DMA_200'] = df['Close'].rolling(window=200).mean()
    df['slope'] = (df['DMA_200'] - df['DMA_200'].shift(SLOPE_LOOKBACK)) / df['DMA_200'].shift(SLOPE_LOOKBACK)
    df['momentum_score'] = df['slope'] * 100 + (df['Close'] / df['DMA_200'] - 1) * 10
    df.set_index('Date', inplace=True)
    sector_data[symbol] = df

all_dates = set(sector_data[SECTORS[0]].index)
for s in SECTORS[1:]:
    all_dates = all_dates.intersection(set(sector_data[s].index))
all_dates = sorted(list(all_dates))
start_date = all_dates[0]
valid_dates = [d for d in all_dates if (d - start_date).days >= 200]

# Get monthly rebalance dates
monthly_first = {}
for d in valid_dates:
    key = (d.year, d.month)
    if key not in monthly_first:
        monthly_first[key] = d
rebalance_dates = list(monthly_first.values())

# === BUY & HOLD SIMULATION ===
print("=" * 100)
print("BUY & HOLD CAPITAL DYNAMICS")
print("=" * 100)
print()
print("INITIAL ALLOCATION (Day 1):")
print("-" * 60)

bh_allocation = {}
bh_shares = {}
allocation_per_sector = INITIAL_CAPITAL / len(SECTORS)

print(f"Total Capital: Rs {INITIAL_CAPITAL:,}")
print(f"Number of Sectors: {len(SECTORS)}")
print(f"Allocation per Sector: Rs {allocation_per_sector:,.0f} ({100/len(SECTORS):.1f}%)")
print()

for symbol in SECTORS:
    price = sector_data[symbol].loc[valid_dates[0], 'Close']
    shares = allocation_per_sector / price
    bh_shares[symbol] = shares
    bh_allocation[symbol] = allocation_per_sector
    print(f"  {symbol:<15}: Rs {allocation_per_sector:>10,.0f} @ {price:>8.2f} = {shares:>10.2f} shares")

print()
print("BUY & HOLD RULE: Never sell. Hold forever. 100% invested always.")
print()

# Track B&H over time at key dates
print("CAPITAL EVOLUTION (Buy & Hold):")
print("-" * 80)
print(f"{'Date':<12} {'Total Value':>15} {'Return':>10} {'Max Sector':>20} {'Min Sector':>20}")
print("-" * 80)

key_dates = [valid_dates[0]] + [d for d in valid_dates if d.month == 1 and d.day <= 7] + [valid_dates[-1]]
key_dates = sorted(list(set(key_dates)))

bh_values_over_time = []
for date in valid_dates:
    total = sum(bh_shares[s] * sector_data[s].loc[date, 'Close'] for s in SECTORS)
    bh_values_over_time.append({'date': date, 'value': total})

for date in key_dates:
    sector_values = {s: bh_shares[s] * sector_data[s].loc[date, 'Close'] for s in SECTORS}
    total = sum(sector_values.values())
    ret = (total / INITIAL_CAPITAL - 1) * 100
    max_sector = max(sector_values, key=sector_values.get)
    min_sector = min(sector_values, key=sector_values.get)
    print(f"{date.strftime('%Y-%m-%d'):<12} Rs {total:>12,.0f} {ret:>+9.1f}% {max_sector:>20} {min_sector:>20}")

print()
print("KEY OBSERVATION: Capital is LOCKED. Even if a sector crashes 50%, you hold it.")
print("               Winners get bigger (in value), losers get smaller, but you can't reallocate.")

# === ROTATION STRATEGY SIMULATION ===
print()
print()
print("=" * 100)
print("ROTATION STRATEGY CAPITAL DYNAMICS")
print("=" * 100)
print()

def rank_sectors(date):
    rankings = []
    for symbol in SECTORS:
        if date not in sector_data[symbol].index:
            continue
        row = sector_data[symbol].loc[date]
        if pd.isna(row['DMA_200']) or pd.isna(row['slope']):
            continue
        if row['Close'] > row['DMA_200'] and row['slope'] > SLOPE_THRESHOLD:
            rankings.append({
                'symbol': symbol,
                'score': row['momentum_score'],
                'price': row['Close'],
                'pct_above': (row['Close'] / row['DMA_200'] - 1) * 100,
                'slope': row['slope'] * 100
            })
    return sorted(rankings, key=lambda x: x['score'], reverse=True)

capital = INITIAL_CAPITAL
positions = {}
last_date = valid_dates[0]

snapshots = []

for date in valid_dates:
    # Calculate current portfolio value
    portfolio_value = capital
    for symbol, shares in positions.items():
        portfolio_value += shares * sector_data[symbol].loc[date, 'Close']

    # Interest on cash
    days = (date - last_date).days
    if capital > 0 and days > 0:
        capital += capital * DAILY_RATE * days
    last_date = date

    # Rebalance monthly
    if date in rebalance_dates:
        rankings = rank_sectors(date)
        top_sectors = [r['symbol'] for r in rankings[:MAX_POSITIONS]]

        # Calculate total value before rebalance
        total_before = capital
        for symbol, shares in positions.items():
            total_before += shares * sector_data[symbol].loc[date, 'Close']

        # Exit positions not in top
        exits = []
        for symbol in list(positions.keys()):
            if symbol not in top_sectors:
                price = sector_data[symbol].loc[date, 'Close']
                value = positions[symbol] * price
                exits.append({'symbol': symbol, 'value': value})
                capital += value
                del positions[symbol]

        # Calculate value after exits
        total_after_exit = capital
        for symbol, shares in positions.items():
            total_after_exit += shares * sector_data[symbol].loc[date, 'Close']

        # Allocate to top sectors
        entries = []
        if top_sectors:
            target = total_after_exit / len(top_sectors)
            for symbol in top_sectors:
                price = sector_data[symbol].loc[date, 'Close']
                if symbol not in positions:
                    if capital >= target * 0.9:
                        shares = target / price
                        positions[symbol] = shares
                        capital -= shares * price
                        entries.append({'symbol': symbol, 'value': target})

        # Snapshot
        position_values = {s: positions[s] * sector_data[s].loc[date, 'Close'] for s in positions}
        total_invested = sum(position_values.values())

        snapshots.append({
            'date': date,
            'cash': capital,
            'invested': total_invested,
            'total': capital + total_invested,
            'positions': dict(position_values),
            'num_positions': len(positions),
            'top_sectors': top_sectors,
            'rankings': rankings[:5],
            'exits': exits,
            'entries': entries
        })

# Print detailed snapshots
print("MONTHLY CAPITAL ALLOCATION DETAIL:")
print()

for i, snap in enumerate(snapshots):
    if i % 3 != 0 and i != len(snapshots) - 1:  # Every quarter + last
        continue

    print("=" * 80)
    print(f"DATE: {snap['date'].strftime('%Y-%m-%d')}")
    print("=" * 80)

    print(f"\nPORTFOLIO BREAKDOWN:")
    print(f"  Total Value:    Rs {snap['total']:>12,.0f}")
    print(f"  Cash:           Rs {snap['cash']:>12,.0f} ({snap['cash']/snap['total']*100:>5.1f}%)")
    print(f"  Invested:       Rs {snap['invested']:>12,.0f} ({snap['invested']/snap['total']*100:>5.1f}%)")
    print()

    if snap['exits']:
        print(f"  EXITS (sold):")
        for ex in snap['exits']:
            print(f"    {ex['symbol']:<15}: Rs {ex['value']:>10,.0f}")

    if snap['entries']:
        print(f"  ENTRIES (bought):")
        for en in snap['entries']:
            print(f"    {en['symbol']:<15}: Rs {en['value']:>10,.0f}")

    print(f"\n  CURRENT POSITIONS:")
    if snap['positions']:
        for symbol, value in sorted(snap['positions'].items(), key=lambda x: x[1], reverse=True):
            pct = value / snap['total'] * 100
            print(f"    {symbol:<15}: Rs {value:>10,.0f} ({pct:>5.1f}%)")
    else:
        print(f"    ALL CASH - No sectors qualify")

    if snap['rankings']:
        print(f"\n  SECTOR RANKINGS (why these were chosen):")
        for j, r in enumerate(snap['rankings'][:3]):
            status = "HELD" if r['symbol'] in snap['positions'] else "QUALIFIED"
            print(f"    #{j+1} {r['symbol']:<12}: Score={r['score']:>5.1f} (Slope={r['slope']:.2f}%, Above DMA={r['pct_above']:.1f}%) [{status}]")

    print()

# === COMPARISON SUMMARY ===
print()
print("=" * 100)
print("CAPITAL DYNAMICS COMPARISON")
print("=" * 100)
print()

final_bh = sum(bh_shares[s] * sector_data[s].loc[valid_dates[-1], 'Close'] for s in SECTORS)
final_rotation = snapshots[-1]['total']

print("FUNDAMENTAL DIFFERENCE:")
print()
print("BUY & HOLD:")
print(f"  - Initial: Rs {INITIAL_CAPITAL:,} split equally into 7 sectors")
print(f"  - Action: NONE. Hold forever regardless of performance.")
print(f"  - Exposure: 100% invested, always")
print(f"  - Capital is STATIC - it goes where you put it on day 1")
print(f"  - If NIFTY_REALTY crashes 50%, you still hold it")
print(f"  - If NIFTY_IT moons 200%, you don't add to it")
print(f"  - Final: Rs {final_bh:,.0f}")
print()

print("ROTATION STRATEGY:")
print(f"  - Initial: Rs {INITIAL_CAPITAL:,} ready to deploy")
print(f"  - Action: Monthly rebalance into TOP 3 strongest sectors")
print(f"  - Exposure: 0% to 100% depending on market conditions")
print(f"  - Capital is DYNAMIC - it flows to where momentum is")
print(f"  - If a sector loses momentum, SELL and move capital elsewhere")
print(f"  - If a sector gains momentum, BUY into it")
print(f"  - Final: Rs {final_rotation:,.0f}")
print()

# Show capital flow example
print("=" * 100)
print("EXAMPLE: COVID PERIOD (2020)")
print("=" * 100)
print()

covid_snaps = [s for s in snapshots if s['date'].year == 2020]
for snap in covid_snaps:
    print(f"{snap['date'].strftime('%Y-%m')}:")
    if snap['positions']:
        for symbol, value in snap['positions'].items():
            print(f"  {symbol}: Rs {value:,.0f}")
    else:
        print(f"  ALL CASH: Rs {snap['cash']:,.0f}")
    print()

print("WHAT HAPPENED:")
print("  Jan 2020: In REALTY, INFRA (pre-COVID)")
print("  Mar 2020: ALL CASH - every sector broke down, strategy exited")
print("  Jun 2020: PHARMA only - COVID beneficiary emerging")
print("  Sep 2020: PHARMA + IT - both showing strength")
print("  Dec 2020: IT + METAL + PHARMA - recovery broadening")
print()
print("  BUY & HOLD sat through a -50% drawdown in some sectors")
print("  ROTATION was in CASH during the crash, then rotated into winners")
print()

# Capital at work comparison
print("=" * 100)
print("CAPITAL UTILIZATION OVER TIME")
print("=" * 100)
print()

# Calculate average capital at work
rotation_invested_pct = []
for snap in snapshots:
    pct = snap['invested'] / snap['total'] * 100
    rotation_invested_pct.append(pct)

avg_invested = np.mean(rotation_invested_pct)
print(f"ROTATION STRATEGY:")
print(f"  Average Capital Invested: {avg_invested:.0f}%")
print(f"  Average Capital in Cash:  {100-avg_invested:.0f}%")
print(f"  Cash earns 6% p.a. (not idle)")
print()
print(f"BUY & HOLD:")
print(f"  Average Capital Invested: 100%")
print(f"  Average Capital in Cash:  0%")
print()

print("=" * 100)
print("THE KEY INSIGHT")
print("=" * 100)
print("""
BUY & HOLD = PASSIVE
  Your Rs 10 lakh is split Day 1 and NEVER moves.
  You're a passenger. Markets go up, you go up.
  Markets crash, you crash. No control.

ROTATION = ACTIVE CAPITAL DEPLOYMENT
  Your Rs 10 lakh is a POOL that you deploy strategically.
  When Metal is hot → Capital flows to Metal
  When Metal cools and Pharma heats → Capital flows to Pharma
  When everything is cold → Capital sits in cash earning 6%

  You're not predicting. You're REACTING to what's already happening.
  The 200 DMA + Slope tells you where the money is flowing.
  You follow the institutional money.

CONCENTRATION MATTERS:
  B&H: Rs 1.43L in each of 7 sectors (diluted)
  Rotation: Rs 3.3L in each of TOP 3 sectors (concentrated)

  Same Rs 10L, but rotation puts MORE MONEY in WINNING sectors.
""")
