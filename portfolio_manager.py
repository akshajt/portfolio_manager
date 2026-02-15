"""
ULTIMATE FUND MANAGER v4 (Capital Rotation Edition)
---------------------------------------------------
Features:
  - 5L Capital Limit.
  - Tax-Aware Sells.
  - "FORCE SWAP": Sells weakest fund to buy a stronger one if out of cash.
"""

import requests
import pandas as pd
import numpy as np
import datetime
import os
import time
import math
import concurrent.futures
import warnings
from textblob import TextBlob
from xml.etree import ElementTree

warnings.filterwarnings("ignore")

# ================= CONFIGURATION =================
FILE_CONSERVATIVE = "conservative_portfolio.xlsx"
FILE_AGGRESSIVE = "aggressive_portfolio.xlsx"

CAPITAL_LIMIT = 500000    
TRADE_SIZE_CON = 50000    
TRADE_SIZE_AGG = 100000   

# ROTATION THRESHOLD (New!)
# The new fund must be at least 30% better than the old one to justify the tax hit.
SWAP_IMPROVEMENT_FACTOR = 1.3 

MAX_WORKERS = 20

# TAX & FEE RULES (FY 2025-26)
TAX_STCG_RATE = 0.20
TAX_LTCG_RATE = 0.125
EXIT_LOAD_RATE = 0.01
EXIT_LOAD_DAYS = 365       

print("=== FUND MANAGER v4 (ROTATION ACTIVE) ===")

# ================= DATA ENGINE =================
class MarketData:
    @staticmethod
    def get_all_schemes():
        try:
            print("   [NETWORK] Fetching Master Fund List...")
            response = requests.get("https://api.mfapi.in/mf", timeout=15)
            return response.json() if response.status_code == 200 else []
        except:
            return []

    @staticmethod
    def get_nav_history(code):
        try:
            url = f"https://api.mfapi.in/mf/{code}"
            data = requests.get(url, timeout=10).json()
            if data['status'] == 'SUCCESS':
                df = pd.DataFrame(data['data'])
                df['date'] = pd.to_datetime(df['date'], format='%d-%m-%Y')
                df['nav'] = pd.to_numeric(df['nav'])
                df = df.sort_values('date')
                return code, df, data['meta']['scheme_name']
        except:
            pass
        return code, None, None

    @staticmethod
    def get_sentiment():
        try:
            url = "https://www.moneycontrol.com/rss/economy.xml"
            resp = requests.get(url, timeout=5)
            tree = ElementTree.fromstring(resp.content)
            scores = [TextBlob(item.find('title').text).sentiment.polarity for item in tree.findall('.//item')]
            return np.mean(scores) if scores else 0
        except:
            return 0

# ================= PORTFOLIO ENGINE =================
class PortfolioManager:
    def __init__(self, filename):
        self.filename = filename
        if not os.path.exists(self.filename):
            self.init_db()

    def init_db(self):
        with pd.ExcelWriter(self.filename, engine='openpyxl') as writer:
            pd.DataFrame(columns=['Scheme Name', 'Code', 'Buy Date', 'Buy NAV', 'Units', 'Invested', 'Current Val']).to_excel(writer, sheet_name='Holdings', index=False)
            pd.DataFrame(columns=['Date', 'Type', 'Scheme', 'Sell Val', 'Gross PnL', 'Exit Load', 'Tax Type', 'Tax Amt', 'Net Profit', 'Reason']).to_excel(writer, sheet_name='Ledger', index=False)

    def get_holdings(self):
        return pd.read_excel(self.filename, sheet_name='Holdings')

    def get_invested_total(self):
        df = self.get_holdings()
        if df.empty: return 0
        return df['Invested'].sum()

    def save_holdings(self, df):
        with pd.ExcelWriter(self.filename, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name='Holdings', index=False)

    def log_sale(self, scheme, sell_val, pnl, exit_load, tax_type, tax_amt, net_profit, reason):
        df = pd.read_excel(self.filename, sheet_name='Ledger')
        new_row = {
            'Date': datetime.date.today(), 'Type': 'SELL', 'Scheme': scheme,
            'Sell Val': sell_val, 'Gross PnL': pnl, 'Exit Load': exit_load,
            'Tax Type': tax_type, 'Tax Amt': tax_amt, 'Net Profit': net_profit,
            'Reason': reason
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        with pd.ExcelWriter(self.filename, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name='Ledger', index=False)

    def log_buy(self, scheme, invested):
        df = pd.read_excel(self.filename, sheet_name='Ledger')
        new_row = {
            'Date': datetime.date.today(), 'Type': 'BUY', 'Scheme': scheme,
            'Sell Val': 0, 'Gross PnL': 0, 'Exit Load': 0,
            'Tax Type': '-', 'Tax Amt': 0, 'Net Profit': 0,
            'Reason': 'New Entry'
        }
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        with pd.ExcelWriter(self.filename, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name='Ledger', index=False)

    def execute_sell(self, index, row, current_nav, reason):
        units = row['Units']
        invested = row['Invested']
        buy_date = pd.to_datetime(row['Buy Date'])
        
        sell_val = units * current_nav
        gross_pnl = sell_val - invested
        
        days_held = (datetime.datetime.now() - buy_date).days
        exit_load = sell_val * EXIT_LOAD_RATE if days_held < EXIT_LOAD_DAYS else 0
        
        tax = 0
        tax_type = "NONE"
        if gross_pnl > 0:
            if days_held < 365:
                tax_type = "STCG (20%)"
                tax = gross_pnl * TAX_STCG_RATE
            else:
                tax_type = "LTCG (12.5%)"
                tax = gross_pnl * TAX_LTCG_RATE

        net_profit = gross_pnl - exit_load - tax
        
        print(f"     -> SOLD {row['Scheme Name']} | Net PnL: {int(net_profit)}")
        self.log_sale(row['Scheme Name'], sell_val, gross_pnl, exit_load, tax_type, tax, net_profit, reason)
        
        holdings = self.get_holdings()
        return holdings.drop(index)

# ================= METRICS & STRATEGY =================
def calculate_metrics(df):
    if len(df) < 200: return None
    nav = df.iloc[-1]['nav']
    r = df.nav.pct_change().dropna()
    
    try: mom = (nav / df.iloc[-126]['nav']) - 1
    except: mom = 0
    ma200 = df['nav'].rolling(200).mean().iloc[-1]
    
    mu, sd = r.mean(), r.std()
    prob = 0.5 if sd == 0 else 0.5 * (1 + math.erf((mu/sd) / math.sqrt(2)))
    vol = r.std()*np.sqrt(252)
    
    return {"nav": nav, "mom": mom, "ma200": ma200, "prob": prob, "vol": vol}

def get_fund_score(m, strategy_type, name):
    score = 0
    if strategy_type == "aggressive":
        if "Small" in name or "Quant" in name or "Mid" in name:
            score = (m['mom'] * 0.6) + (m['prob'] * 0.4)
    else:
        if "Large" in name or "Flexi" in name:
            dist = (m['nav'] - m['ma200']) / m['ma200']
            if 0 < dist < 0.15: score = 1/m['vol']
    return score

def run_strategy(pm, candidates, strategy_type, sentiment):
    print(f"\n[{strategy_type.upper()}] Running Cycle...")
    
    # 1. CLEANUP & SCORE EXISTING HOLDINGS
    holdings = pm.get_holdings()
    indices_to_drop = []
    
    # We need to track the "weakest link" in our current portfolio
    lowest_score = 999
    lowest_score_idx = -1
    lowest_score_row = None
    lowest_score_nav = 0
    
    if not holdings.empty:
        for idx, row in holdings.iterrows():
            code, df, _ = MarketData.get_nav_history(str(row['Code']))
            if df is None: continue
            
            m = calculate_metrics(df)
            if not m: continue
            
            # Recalculate Score for current holding
            current_holding_score = get_fund_score(m, strategy_type, row['Scheme Name'])
            
            # Track the worst performer
            if current_holding_score < lowest_score:
                lowest_score = current_holding_score
                lowest_score_idx = idx
                lowest_score_row = row
                lowest_score_nav = m['nav']

            # Standard Exit Logic (Stop Loss / Trend Break)
            sell = False
            reason = ""
            pnl_pct = (m['nav'] - row['Buy NAV']) / row['Buy NAV']
            
            if strategy_type == "aggressive":
                if pnl_pct < -0.10: sell=True; reason="Stop Loss"
                elif m['mom'] < 0 and pnl_pct > 0.15: sell=True; reason="Mom Faded"
            else:
                if m['nav'] < m['ma200']: sell=True; reason="Trend Break"

            if sell:
                holdings = pm.execute_sell(idx, row, m['nav'], reason)
                indices_to_drop.append(idx)
        
        if indices_to_drop: pm.save_holdings(holdings)

    # 2. IDENTIFY BEST NEW CANDIDATE
    scored = []
    for c in candidates:
        m = c['metrics']
        score = get_fund_score(m, strategy_type, c['name'])
        if score > 0: scored.append({**c, "score": score})

    scored.sort(key=lambda x: x['score'], reverse=True)
    
    if not scored:
        print("   [NO CANDIDATES] No funds passed the filter.")
        return

    best_new_fund = scored[0]
    trade_size = TRADE_SIZE_AGG if strategy_type == "aggressive" else TRADE_SIZE_CON
    
    # 3. CAPITAL CHECK & SWAP LOGIC
    invested = pm.get_invested_total()
    cash_available = CAPITAL_LIMIT - invested
    
    print(f"   [CHECK] Best New: {best_new_fund['name']} (Score: {round(best_new_fund['score'],2)})")
    print(f"   [CHECK] Cash: ₹{int(cash_available)} | Trade Size: ₹{trade_size}")

    # SCENARIO A: HAVE CASH -> BUY
    if cash_available >= trade_size:
        # Check dupes
        holdings = pm.get_holdings()
        if str(best_new_fund['code']) not in holdings['Code'].astype(str).values:
            buy_fund(pm, best_new_fund, trade_size)
            
    # SCENARIO B: NO CASH -> TRY SWAP
    else:
        print("   [NO CASH] Checking for swap opportunities...")
        
        # Can we swap? 
        # Logic: New Score must be X% better than Worst Existing Score
        if lowest_score_idx != -1:
            print(f"   [COMPARE] New ({round(best_new_fund['score'],2)}) vs Weakest ({round(lowest_score,2)})")
            
            if best_new_fund['score'] > (lowest_score * SWAP_IMPROVEMENT_FACTOR):
                print(f"   [SWAP SIGNAL] Upgrading portfolio! Selling {lowest_score_row['Scheme Name']}...")
                
                # 1. Force Sell Weakest
                pm.execute_sell(lowest_score_idx, lowest_score_row, lowest_score_nav, f"Swap for Better Fund ({best_new_fund['name']})")
                
                # 2. Buy New (using the freed up cash + residual)
                # Note: Realistically cash settles T+2, but for script logic we assume available next day
                buy_fund(pm, best_new_fund, trade_size)
            else:
                print("   [HOLD] New opportunity not strong enough to justify swap taxes.")

def buy_fund(pm, fund, amount):
    holdings = pm.get_holdings()
    units = amount / fund['metrics']['nav']
    new_row = {
        'Scheme Name': fund['name'], 'Code': fund['code'],
        'Buy Date': datetime.date.today(), 'Buy NAV': fund['metrics']['nav'],
        'Units': units, 'Invested': amount, 'Current Val': amount
    }
    holdings = pd.concat([holdings, pd.DataFrame([new_row])], ignore_index=True)
    pm.save_holdings(holdings)
    pm.log_buy(fund['name'], amount)
    print(f"   -> [BUY EXECUTED] {fund['name']}")

# ================= MAIN =================
def main():
    pm_con = PortfolioManager(FILE_CONSERVATIVE)
    pm_agg = PortfolioManager(FILE_AGGRESSIVE)
    
    # 1. SCAN MARKET
    all_funds = MarketData.get_all_schemes()
    targets = [f for f in all_funds if 'Direct' in f['schemeName'] and 'Growth' in f['schemeName']]
    
    import random
    random.shuffle(targets)
    
    print(f"   [SCAN] Found {len(targets)} target funds. Downloading NAV history...")
    candidates = []
    completed = 0
    failed = 0
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(MarketData.get_nav_history, t['schemeCode']): t for t in targets}
        total = len(futures)
        
        for future in concurrent.futures.as_completed(futures):
            try:
                code, df, name = future.result()
                if df is not None:
                    m = calculate_metrics(df)
                    if m: 
                        candidates.append({"code": code, "name": name, "metrics": m})
                        completed += 1
                else:
                    failed += 1
            except:
                failed += 1
            
            # Progress every 50 funds
            if (completed + failed) % 50 == 0:
                print(f"   [PROGRESS] {completed + failed}/{total} processed ({completed} valid, {failed} failed) | {len(candidates)} candidates")

    print(f"   [ANALYSIS COMPLETE] {len(candidates)} valid funds found from {total} targets ({failed} failed)")
    
    sent = MarketData.get_sentiment()
    run_strategy(pm_con, candidates, "conservative", sent)
    run_strategy(pm_agg, candidates, "aggressive", sent)
    
    print("\n=== CYCLE COMPLETE ===")

if __name__ == "__main__":
    main()