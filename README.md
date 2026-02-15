# FUND MANAGER v2 (Tax-Aware & Full Cycle)

A sophisticated mutual fund portfolio management system that automates buying and selling decisions using two distinct strategies: **Aggressive** and **Conservative**. The system is tax-aware, calculates exit loads and capital gains, and manages parallel portfolio tracking.

---

## 📋 Features

### Core Capabilities
- **Dual Strategy Management**: Run aggressive and conservative portfolios simultaneously
- **Full Market Scan**: Downloads and analyzes 500+ mutual fund schemes in parallel
- **Tax-Aware Trading**: Calculates STCG (20%) and LTCG (12.5%) taxes automatically
- **Exit Load Handling**: 1% exit load applies to positions held < 365 days
- **Sentiment Analysis**: Uses market sentiment from Moneycontrol RSS feeds
- **Trade Ledger**: Complete audit trail of all buy/sell transactions
- **Parallel Processing**: Multi-threaded fund data fetching (20 concurrent workers)

---

## 🚀 Installation

### Requirements
```bash
pip install -r requirements.txt
```

### Python Environment
- Python 3.8+
- Dependencies:
  - `requests` - HTTP requests for market data
  - `pandas` - Data manipulation and Excel export
  - `numpy` - Numerical calculations
  - `textblob` - Sentiment analysis
  - `openpyxl` - Excel file operations

---

## ⚙️ Configuration

### File Locations
```python
FILE_CONSERVATIVE = "conservative_portfolio.xlsx"  # Conservative strategy output
FILE_AGGRESSIVE = "aggressive_portfolio.xlsx"      # Aggressive strategy output
```

### Tax Rules (FY 2025-26)
| Parameter | Value | Notes |
|-----------|-------|-------|
| STCG Rate | 20% | Short-term capital gains (< 1 year) |
| LTCG Rate | 12.5% | Long-term capital gains (> 1 year) |
| Exit Load | 1% | Applied if held < 365 days |
| LTCg Threshold | 365 days | Holding period threshold |

### Performance Tuning
```python
MAX_WORKERS = 20  # Parallel download threads (increase for speed, decrease for API safety)
```

### Progress Tracking
During execution, the system prints progress every 50 funds processed:
```
[PROGRESS] 50/2000 processed (48 valid, 2 failed) | 48 candidates
[PROGRESS] 100/2000 processed (95 valid, 5 failed) | 95 candidates
```
This helps monitor long-running scans across all available funds.

---

## 📊 Strategy Comparison

### Aggressive Strategy
**Profile**: High-risk, momentum-driven

| Aspect | Details |
|--------|---------|
| **Fund Selection** | Small-cap, mid-cap, quantitative funds |
| **Entry Score** | Momentum (60%) + Probability (40%) |
| **Investment Size** | ₹100,000 per position |
| **Exit Signals** | Stop loss at -10% OR momentum fade + 15% profit |
| **Tax Efficiency** | Lower (frequent trades trigger STCG 20%) |
| **Risk Profile** | High volatility, quick drawdowns |
| **Ideal For** | Bull markets, active monitoring |

### Conservative Strategy
**Profile**: Low-risk, trend-following

| Aspect | Details |
|--------|---------|
| **Fund Selection** | Large-cap, flexi-cap funds |
| **Entry Score** | Volatility minimization, MA200 proximity (0-15% above) |
| **Investment Size** | ₹50,000 per position |
| **Exit Signals** | Price falls below 200-day moving average (trend break) |
| **Tax Efficiency** | Higher (longer holds trigger LTCG 12.5%) |
| **Risk Profile** | Low volatility, steady gains |
| **Ideal For** | Sideways markets, passive management |

#### Quick Comparison
| Factor | Aggressive | Conservative | Winner |
|--------|-----------|--------------|--------|
| Return Potential | High | Moderate | Aggressive (bull markets) |
| Drawdown Risk | High | Low | Conservative |
| Tax Efficiency | Poor (STCG 20%) | Excellent (LTCG 12.5%) | Conservative |
| Trade Frequency | High | Low | Depends on market |
| Signal Quality | Volatile | Reliable | Conservative |
| Capital Need | Higher (100k/trade) | Lower (50k/trade) | Conservative |

---

## 🔧 How to Run

### Basic Execution
```bash
python portfolio_manager.py
```

### Output
The system creates two Excel files with the following sheets:

#### Holdings Sheet
```
Columns: Scheme Name, Code, Buy Date, Buy NAV, Units, Invested, Current Val
Purpose: Current portfolio snapshot
```

#### Ledger Sheet
```
Columns: Date, Type, Scheme, Sell Val, Gross PnL, Exit Load, Tax Type, Tax Amt, Net Profit, Reason
Purpose: Complete trade history and audit trail
```

---

## 💰 Tax Calculation Logic

### Short-Term Capital Gains (STCG) - Holding < 365 days
```
Gross PnL = (Sell Value) - (Invested Amount)
Exit Load = Sell Value × 1% (if held < 365 days, else 0)
Tax = Gross PnL × 20%
Net Profit = Gross PnL - Exit Load - Tax
```

### Long-Term Capital Gains (LTCG) - Holding ≥ 365 days
```
Gross PnL = (Sell Value) - (Invested Amount)
Exit Load = 0 (no exit load after 365 days)
Tax = Gross PnL × 12.5%
Net Profit = Gross PnL - Tax
```

**Note**: LTCG has a ₹1,25,000 annual exemption (simplified in code, implement as needed)

---

## 📈 Key Metrics

### Calculate Metrics Function
Returns for each fund:
- **NAV**: Current Net Asset Value
- **Momentum (MOM)**: 6-month price momentum relative to 126 trading days ago
- **MA200**: 200-day moving average
- **Probability (PROB)**: Bayes probability of upward movement using mean/std dev
- **Volatility (VOL)**: Annualized volatility (std dev × √252)

### Entry Scoring

**Aggressive**:
```
Score = (Momentum × 0.6) + (Probability × 0.4)
Threshold: Score > 0.15
Fund Type: Small Cap, Mid Cap, Quant
```

**Conservative**:
```
Score = 1 / Volatility
Threshold: Score > 5.0
Fund Type: Large Cap, Flexi Cap
Condition: MA200 distance between 0% and 15%
```

---

## 📁 Project Structure

```
portfolio_manager/
├── portfolio_manager.py          # Main application
├── requirements.txt               # Python dependencies
├── README.md                      # This file
├── conservative_portfolio.xlsx    # Conservative strategy output
└── aggressive_portfolio.xlsx      # Aggressive strategy output
```

---

## 🔗 Data Sources

### Market Data
- **API**: [MF API](https://api.mfapi.in) - Free mutual fund NAV data
- **Coverage**: 2000+ direct growth mutual fund schemes
- **Update Frequency**: Daily

### Sentiment Analysis
- **Source**: Moneycontrol economy RSS feed
- **Tool**: TextBlob sentiment polarity analysis

---

## 🎯 Usage Scenarios

### Scenario 1: Bull Market (2024-2025)
- **Recommended**: Aggressive portfolio
- **Reason**: Momentum strategies outperform in trending markets
- **Expected**: Faster gains but higher taxes

### Scenario 2: Sideways Market (Consolidation)
- **Recommended**: Conservative portfolio
- **Reason**: Trend breaks less frequent, volatility plays against aggressive
- **Expected**: Lower returns but smoother ride

### Scenario 3: High Volatility (Market Crash)
- **Recommended**: Split or lean conservative
- **Reason**: Aggressive stops may trigger; conservative weathered better
- **Expected**: Conservative shows lower drawdowns

### Scenario 4: Tax Planning (Year-end)
- **Recommended**: Harvest conservative portfolio
- **Reason**: LTCG 12.5% vs STCG 20% saves taxes
- **Expected**: 7.5% tax saving on gains > ₹1,25,000

---

## ⚠️ Limitations & Notes

1. **LTCG Exemption**: Code uses simplified ₹0 exemption. Implement ₹1,25,000 limit per assessee in production
2. **Market Hours**: API calls should be optimized to post-market hours to avoid intra-day fluctuations
3. **Entry Threshold**: Aggressive threshold (0.15) is arbitrary; backtest for optimal values
4. **Rebalancing**: No portfolio rebalancing logic; each buy is independent
5. **Sector Diversity**: No sector checks; can accumulate similar funds
6. **Full Scan Time**: Scanning all 2000+ funds may take 10-20 minutes (depending on network and MAX_WORKERS setting)

---

## 🔍 Monitoring & Maintenance

### Daily Tasks
- Run script post-market (4:00 PM IST)
- Check ledger for unexpected sells
- Monitor open positions

### Monthly Tasks
- Review holdings concentration
- Check portfolio allocation vs. targets
- Analyze tax impact year-to-date

### Annual Tasks (FY End)
- Harvest losses for tax loss deferral
- Calculate total STCG and LTCG
- Plan for ₹1,25,000 LTCG exemption
- File ITR with accurate cost basis

---

## 📞 Troubleshooting

### API Failures
```python
# If funds fail to download, increase timeout
requests.get(url, timeout=15)  # Increase from 10 to 15
```

### Slow Performance
```python
# Reduce fund sample
targets = targets[:300]  # Lower from 500
```

### Excel Read Errors
```bash
pip install --upgrade openpyxl
# Ensure no funds are holding the .xlsx files
```

---

## 📚 References

- [API Documentation - MF API](https://mfapi.in/)
- [Mutual Fund Taxation in India](https://www.incometaxindia.gov.in)
- [Moneycontrol](https://www.moneycontrol.com)

---

## 📄 License

This project is provided as-is for educational and personal use. Consult a financial advisor before deploying with real capital.

---

## 🤝 Contributing

To improve this system:
1. Add sector/category filters
2. Implement portfolio rebalancing
3. Add email alerts for trades
4. Create dashboard for monitoring
5. Backtest strategies on historical data

---

**Last Updated**: February 15, 2026  
**Version**: 2.0 (Tax-Aware & Full Cycle)
