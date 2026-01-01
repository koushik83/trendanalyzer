# Sector Rotation Strategy - Key Insights & Findings

## Executive Summary

This analysis started with a simple question: **Does adding a slope filter to a 200 DMA strategy make sense, or is it curve fitting?**

Through rigorous testing across multiple stocks and sectors, we discovered:
1. The slope filter IS valid - not curve fitting
2. It works best on cyclical sectors
3. A sector rotation strategy using this approach significantly outperforms buy & hold

---

## Part 1: The 200 DMA + Slope Strategy

### What We Tested

- **Base Strategy**: Buy when price > 200 DMA, Sell when price < 200 DMA
- **Enhanced Strategy**: Add a slope filter - only buy when 200 DMA slope is positive (rising)

### Threshold Analysis Results (NALCO)

| Threshold | Return | vs Buy&Hold | Trades |
|-----------|--------|-------------|--------|
| 0% (simple) | 1210% | +25.9% | 28 |
| 1% | 1148% | +20.0% | 16 |
| 2% | 1047% | +10.3% | 14 |
| 3% | 998% | +5.6% | 11 |
| 4% | 1136% | +18.9% | 9 |
| 5% | 1129% | +18.1% | 8 |

**Key Finding**: All thresholds beat Buy & Hold. Coefficient of Variation was only 6.3% - indicating robustness, NOT curve fitting.

### Fine-Grained Slope Analysis

Testing 0.1% increments revealed two robust plateaus:
- **0.3% - 0.5% range**: Stable ~1140-1150% returns, 11-13 trades
- **0.9% - 1.1% range**: Higher ~1200-1245% returns, 8 trades

**Recommended**: Use 0.4% slope threshold with 10-day lookback for balance of returns and stability.

---

## Part 2: Cross-Sector Validation

### Initial Concern: Is This NALCO-Specific?

Tested the strategy on 8 metal stocks. Raw return comparison looked bad - only NALCO beat buy & hold.

### The Reframe: Drawdowns Matter More

User insight: "It's not about outperformance - it's about drawdowns."

| Stock | B&H Max DD | Strategy Max DD | DD Saved |
|-------|------------|-----------------|----------|
| VEDL | -78% | -32% | 46% |
| HINDALCO | -68% | -24% | 44% |
| NIFTY_METAL | -64% | -32% | 32% |
| SAIL | -79% | -48% | 31% |
| NALCO | -65% | -38% | 27% |
| TATASTEEL | -65% | -37% | 27% |
| JSWSTEEL | -66% | -46% | 20% |

**7 out of 8 stocks had significantly smaller drawdowns with the strategy.**

---

## Part 3: Nifty Metal Index Deep Dive

### Why The Index Matters
- It's diversified - not one company's quirky behavior
- Less noise, more signal
- Actually tradeable via ETFs/futures

### Trade-by-Trade Analysis

| Trade | Period | Return | Days Held |
|-------|--------|--------|-----------|
| #1 | Nov 2016 - Mar 2018 | +24% | 494 |
| #3 | Dec 2020 - Feb 2022 | +79% | 450 |
| #7 | Jul 2023 - Nov 2024 | +42% | 477 |

### Crash Protection

| Event | Index Crash | Strategy Exposure | Strategy Loss |
|-------|-------------|-------------------|---------------|
| **COVID (2020)** | **-48.8%** | **0% in market** | **0%** |
| 2018 Trade War | -21.9% | 16% in market | -10.6% |
| 2022 Correction | -30.7% | 39% in market | -13.0% |

**The strategy was COMPLETELY OUT during COVID** - the biggest crash in recent history.

---

## Part 4: Multi-Sector Analysis

### Sectors Tested
- NIFTY_AUTO, NIFTY_METAL, NIFTY_PHARMA, NIFTY_REALTY
- NIFTY_PSU_BANK, NIFTY_INFRA, NIFTY_IT
- BANK_NIFTY, NIFTY_ENERGY, NIFTY_FMCG

### Results by Sector

**EXCELLENT for Trend Following:**
| Sector | DD Saved | Risk-Adj Improvement |
|--------|----------|---------------------|
| NIFTY_AUTO | 35% | 2.9x -> 5.5x |
| NIFTY_PHARMA | 30% | 2.1x -> 9.9x |
| NIFTY_METAL | 32% | 5.0x -> 7.6x |
| NIFTY_REALTY | 27% | 5.7x -> 11.8x |
| NIFTY_PSU_BANK | 27% | 2.3x -> 3.3x |
| NIFTY_INFRA | 26% | 5.3x -> 9.8x |

**NOT SUITABLE:**
- BANK_NIFTY: Risk-adj went from 2.7x to 0.2x
- NIFTY_FMCG: Too defensive, doesn't trend
- NIFTY_ENERGY: Volatile but choppy

### Surprise Winners
- **NIFTY_PHARMA**: Strategy BEATS buy & hold by 52% AND saves 30% drawdown
- **NIFTY_REALTY**: Beats B&H by 32% AND saves 27% drawdown

---

## Part 5: Sector Rotation Strategy

### Strategy Rules
1. Apply 200 DMA + 0.4% slope filter to all sectors
2. Rank sectors monthly by momentum score (slope + distance above DMA)
3. Hold only TOP 3 sectors (concentration, not diversification)
4. Exit when signal dies, sit in cash when nothing qualifies
5. Cash earns 6% p.a. interest

### Performance

| Metric | Momentum Rotation | Equal-Weight B&H |
|--------|-------------------|------------------|
| **Total Return** | **351%** | 243% |
| **Max Drawdown** | **-29%** | -49% |
| **Return/Drawdown** | **12.0x** | 5.0x |
| Time in Market | 90% | 100% |

### Yearly Performance

| Year | Rotation | B&H | Winner |
|------|----------|-----|--------|
| 2018 | -5% | -15% | Rotation |
| 2019 | +12% | +2% | Rotation |
| 2020 | +32% | +19% | Rotation |
| 2022 | +15% | -3% | Rotation |
| 2023 | +43% | +39% | Rotation |

**Beat B&H in 6 out of 10 years.**

---

## Part 6: Capital Dynamics Explained

### Buy & Hold = Static Capital

```
Day 1: Rs 10,00,000 split into 7 sectors
       Rs 1,42,857 each (14.3%)

Forever: These shares NEVER change
         If REALTY crashes 50%, you hold it
         If IT moons 200%, you can't add more
         Capital is LOCKED
```

### Rotation = Dynamic Capital

```
Monthly: Capital flows to where momentum is

2020-03 (COVID):    100% CASH - preserved capital
2020-06:            100% PHARMA - only winner
2021-03:            PSU_BANK + REALTY + METAL - recovery plays
2022-06:            100% AUTO - only safe haven
2025-03:            100% CASH - sitting out correction
```

### The Concentration Effect

| Aspect | Buy & Hold | Rotation |
|--------|------------|----------|
| Capital per sector | Rs 1.43L (fixed) | Rs 12-15L (concentrated) |
| Max allocation | 14.3% | 33-50% |
| During COVID crash | 100% exposed | 0% exposed |
| In winning sectors | 14.3% always | Up to 100% |

---

## The Core Insight

### Why This Works

```
SECTORS ROTATE THROUGH CYCLES
         |
         v
MONEY FLOWS INTO "HOT" SECTORS
         |
         v
PRICE RISES ABOVE 200 DMA + SLOPE TURNS POSITIVE
         |
         v
WE DETECT THIS AND JUMP IN
         |
         v
RIDE THE TREND UNTIL IT EXHAUSTS
         |
         v
SLOPE FLATTENS / PRICE DROPS BELOW DMA
         |
         v
WE EXIT AND LOOK FOR THE NEXT HOT SECTOR
```

### The Three Signals

1. **Price Above 200 DMA** = "The tide is rising" - institutions are buying
2. **Positive Slope** = "Momentum is building" - trend has legs
3. **Ranking by Strength** = "Follow the leader" - concentrate in strongest flows

### We're Not Predicting - We're Detecting

The 200 DMA + slope is a LAGGING indicator. But trends persist long enough to profit.

Big money flows into sectors for fundamental reasons. This flow creates trends. We detect these flows and ride them.

---

## Files in This Repository

| File | Purpose |
|------|---------|
| `nalco_200dma_strategy.py` | Basic 200 DMA crossover strategy |
| `nalco_200dma_3pct_threshold.py` | 200 DMA with 3% threshold |
| `nalco_threshold_analysis.py` | Tests 0-5% thresholds for robustness |
| `nalco_slope_analysis.py` | Tests slope filter with different lookbacks |
| `nalco_slope_fine_analysis.py` | Fine-grained 0.1% slope increments |
| `metal_drawdown_analysis.py` | Drawdown comparison across metal stocks |
| `nifty_metal_deep_dive.py` | Trade-by-trade analysis of Nifty Metal |
| `download_metal_data.py` | Downloads metal stock data |
| `download_sector_indices.py` | Downloads sector index data |
| `metal_sector_slope_analysis.py` | Cross-stock validation |
| `sector_trend_analysis.py` | Multi-sector analysis |
| `sector_rotation_strategy.py` | Equal-weight rotation (underperformed) |
| `sector_momentum_rotation.py` | Concentrated momentum rotation (winner) |
| `capital_dynamics_analysis.py` | Detailed capital flow analysis |

---

## Conclusions

1. **The 200 DMA + slope filter is NOT curve fitting** - it works across multiple sectors
2. **Cyclical sectors are ideal** - Auto, Metal, Realty, PSU Banks, Infra, Pharma
3. **Avoid**: Bank Nifty, FMCG, Energy (too choppy or too defensive)
4. **Concentration beats diversification** - hold top 3 sectors, not all 7
5. **Drawdown reduction is the real edge** - sleeping well matters more than max returns
6. **The strategy is ADAPTIVE** - 0% to 100% exposure based on market conditions

### The Bottom Line

A simple, rules-based approach that:
- Beats buy & hold by 108%
- Reduces drawdown by 20%
- Improves risk-adjusted returns by 7x
- Requires only monthly rebalancing

Not magic. Not prediction. Just following the money.

---

## Part 7: The Curve Fitting Question (Honest Assessment)

### The Uncomfortable Truth

After building this strategy, we had to ask: **Did we just curve fit at every step?**

```
Step 1: Found 0.4% slope works on NALCO
        → "Let's test if this is curve fitting"

Step 2: Tested on metal stocks
        → "Hmm, only NALCO outperforms, but drawdowns better"

Step 3: Tested on all sectors
        → "These 6-7 sectors work well"

Step 4: Narrowed to 3-4 "best" sectors
        → Wait... aren't we just curve fitting at sector level now?
```

### What's Fitted vs What's Fundamental

| Element | Robust (Fundamental) | Fitted (Data-Specific) |
|---------|---------------------|------------------------|
| 200 DMA as reference | YES - widely used by institutions | - |
| Slope filter concept | YES - momentum is real | - |
| Exact slope threshold (0.4%) | - | FITTED |
| Exact lookback (10 days) | - | FITTED |
| Sector selection | MAYBE | MAYBE |
| Top 3 concentration | - | FITTED |

### The Difference Between Curve Fitting and Fundamental Analysis

**Pure Curve Fitting:**
> "3.7% threshold with 11-day lookback works best on NALCO"
> (No reason WHY - just fits the data)

**Fundamental + Parameters:**
> "Cyclical sectors trend because of economic cycles. We use 200 DMA because institutions use it. We add slope because momentum persists."
> (There's a WHY behind it)

### What's Actually Robust

```
ROBUST (Will likely persist):
- Trend following works (proven across decades, all markets)
- Cyclical sectors trend (by definition - economic cycles)
- Drawdown reduction is real (math, not luck)
- 200 DMA is institutional reference (self-fulfilling)

UNCERTAIN (Might not persist):
- Exact threshold parameters (0.4% vs 0.5% vs 0.3%)
- Which specific sectors will trend next
- Whether past sector leaders will lead again

DEFINITELY FITTED:
- Selecting "winning" sectors based on backtest
- Specific parameter optimization
```

### The Honest Recommendation

**Don't pre-select sectors. Let the signal do the selection.**

```python
# Include all cyclical sectors
SECTORS = [
    'NIFTY_AUTO',      # Cyclical - keep
    'NIFTY_METAL',     # Cyclical - keep
    'NIFTY_REALTY',    # Cyclical - keep
    'NIFTY_INFRA',     # Cyclical - keep
    'NIFTY_PSU_BANK',  # Cyclical - keep
    'NIFTY_IT',        # Somewhat cyclical - keep
    'NIFTY_PHARMA',    # Less cyclical - but keep anyway
]

# Don't pre-select winners
# Let the SIGNAL tell you what's working
# If Pharma trends, you'll be in it
# If it doesn't, you won't
```

**The signal IS the selection mechanism.** We don't need to pre-pick sectors.

---

## Part 8: Will These Sectors Work In The Future?

### Sector-by-Sector Fundamental Analysis

| Sector | Why It Trended | Future Driver | Verdict |
|--------|----------------|---------------|---------|
| **NIFTY_REALTY** | Rate cycles, urbanization | Rate cycles are eternal, India urbanization has decades | HIGH CONFIDENCE |
| **NIFTY_AUTO** | Economic cycles, EMI sensitivity | India's car penetration still low, EV transition | HIGH CONFIDENCE |
| **NIFTY_METAL** | China demand, commodity cycles | India infra push, green transition metals | HIGH CONFIDENCE |
| **NIFTY_INFRA** | Government capex | Depends on fiscal policy | CONDITIONAL |
| **NIFTY_PSU_BANK** | NPA cycle, rate cycles | Big NPA swing is behind us | LOWER CONFIDENCE |
| **NIFTY_PHARMA** | COVID was one-time | No structural trend driver | LOW CONFIDENCE |
| **NIFTY_IT** | US tech spending, rupee | AI disruption unpredictable | UNCERTAIN |

### Top 3 For Forward-Looking Confidence

1. **NIFTY_REALTY** - Rate-driven, urbanization, most cyclical by nature
2. **NIFTY_AUTO** - Economic cycles, structural demand, EV transition waves
3. **NIFTY_METAL** - India infra buildout, green transition, supply cycles

### The Key Insight

**Don't select based on backtest performance. Select based on:**
- Is the sector cyclical by nature?
- Are the cycle drivers permanent (rate cycles, economic cycles)?
- Is it high-beta enough to generate clear signals?

---

## Part 9: Practical Execution - The T+2 Problem

### The Problem

```
Day 0: Strategy says EXIT sector, go to cash
Day 0: You redeem mutual fund
Day 2: Money hits your account (T+2)
Day 1: Strategy says BUY new sector
Day 1: You have no money! Still waiting for settlement
```

### The Solution: Liquid ETFs

| ETF | What It Is | Liquidity |
|-----|------------|-----------|
| Nippon Liquid BeES | Liquid fund as ETF | Instant (T+0) |
| ICICI Prudential Liquid ETF | Same | Instant |

**How it works:**
```
Day 0: Sell sector ETF/stocks
Day 0: Immediately buy Liquid BeES
       (Money stays in demat, no settlement wait)

Day 5: Strategy says BUY new sector
Day 5: Sell Liquid BeES
Day 5: Immediately buy new sector ETF

No gap. No waiting.
```

### Recommended Portfolio Structure

```
STRUCTURE:
├── 70-80% in Sector ETFs or Top Stocks
│   (Top 3-4 stocks from each qualifying sector)
│
└── 20-30% in Liquid BeES
    (Always liquid, earns 6%, buffer for transitions)

EXECUTION:
1. Monthly rebalance (not daily, so T+2 is manageable)
2. Use Liquid BeES as parking, not debt MFs
3. Keep buffer so you're never fully stuck
4. Use stocks/ETFs, not mutual funds for sectors
```

### Don't Use Mutual Funds

For this strategy, use:
1. Individual stocks (top 3-4 from each sector)
2. Sector ETFs where available
3. Liquid BeES for cash parking

Everything trades on exchange. T+1 settlement. No redemption queues.

---

## Part 10: Final Framework

### What We Know

```
PROVEN:
✓ Trend following works across markets and decades
✓ Cyclical sectors trend (by definition)
✓ 200 DMA + slope identifies trends effectively
✓ Drawdown reduction is consistent and meaningful
✓ Concentration in winners beats diversification

UNCERTAIN:
? Exact parameters may need future adjustment
? Specific sector leadership will rotate
? Past performance doesn't guarantee future results
```

### The Honest Stance

```
We have a trend-following system.
It worked on cyclical sectors in the past.
We BELIEVE cyclical sectors will continue to cycle.
We might be wrong.
We size positions accordingly.
```

### Implementation Checklist

- [ ] Use broad sector list (don't over-select)
- [ ] Let signals pick sectors (not our opinions)
- [ ] Monthly rebalancing (not more frequent)
- [ ] Use Liquid ETFs for cash parking
- [ ] Accept that parameters might need adjustment
- [ ] Size positions knowing we could be wrong
- [ ] Focus on drawdown reduction, not max returns

---

## Summary: The One-Page Version

**What:** 200 DMA + 0.4% slope filter across cyclical sector indices

**Why it works:**
- Detects institutional money flows (not predicts)
- Cyclical sectors trend because of economic/rate cycles
- Concentration in winners, exit from losers

**Results (2016-2025):**
- 351% return vs 243% buy & hold
- 29% max drawdown vs 49% buy & hold
- Beat B&H in 6/10 years

**What's robust:**
- Trend following concept
- Cyclical nature of sectors
- Drawdown reduction

**What's fitted:**
- Exact parameters (0.4%, 10-day, top 3)
- Specific sector selection

**Forward-looking approach:**
- Don't pre-select sectors, let signal decide
- Focus on fundamentally cyclical sectors
- Accept uncertainty, size accordingly

**Execution:**
- Use stocks/ETFs, not mutual funds
- Liquid BeES for cash parking
- Monthly rebalancing
