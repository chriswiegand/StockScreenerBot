import yfinance as yf
import pandas as pd
import pandas_ta as ta
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import json
import subprocess
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from tqdm import tqdm
import time

# Load environment
load_dotenv()
EMAIL_SENDER = os.getenv('EMAIL_SENDER')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
EMAIL_RECEIVER = os.getenv('EMAIL_RECEIVER')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.1:8b')

def get_sp500_tickers():
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    headers = {'User-Agent': 'Mozilla/5.0'}
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, 'html.parser')
    table = soup.find('table', {'id': 'constituents'})
    tickers = []
    for row in table.find_all('tr')[1:]:
        ticker = row.find_all('td')[0].text.strip()
        tickers.append(ticker.replace('.', '-'))
    return tickers

def get_sp400_tickers():
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_400_companies"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        table = soup.find('table', {'id': 'constituents'})
        tickers = []
        for row in table.find_all('tr')[1:]:
            ticker = row.find_all('td')[0].text.strip()
            tickers.append(ticker.replace('.', '-'))
        return tickers
    except: return []

def get_sp600_tickers():
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        table = soup.find('table', {'id': 'constituents'})
        tickers = []
        for row in table.find_all('tr')[1:]:
            ticker = row.find_all('td')[0].text.strip()
            tickers.append(ticker.replace('.', '-'))
        return tickers
    except: return []

def get_performance_stats(ticker):
    """Utility to get 30d, 180d, and 1y performance for a ticker."""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="1y")
        if len(hist) < 30: return 0, 0, 0
        curr = hist['Close'].iloc[-1]
        p30 = ((curr / hist['Close'].iloc[-30]) - 1) * 100
        p180 = ((curr / hist['Close'].iloc[-min(len(hist), 180)]) - 1) * 100
        p1y = ((curr / hist['Close'].iloc[0]) - 1) * 100
        return p30, p180, p1y
    except: return 0, 0, 0

def screen_stocks(tickers):
    print(f"Downloading technical data for {len(tickers)} stocks...")
    chunk_size = 50
    all_data = pd.DataFrame()
    clean_tickers = [t.strip().upper() for t in tickers if t and len(str(t)) < 6]

    for i in range(0, len(clean_tickers), chunk_size):
        chunk = clean_tickers[i:i+chunk_size]
        try:
            time.sleep(1.5) 
            chunk_data = yf.download(chunk, period="200d", group_by='ticker', progress=False, timeout=30)
            if not chunk_data.empty:
                if all_data.empty: all_data = chunk_data
                else: all_data = pd.concat([all_data, chunk_data], axis=1)
        except: continue

    candidates = []
    print("Filtering with Strict Criteria...")
    valid_tickers = [t for t in clean_tickers if t in all_data.columns.levels[0]]
    
    for ticker in tqdm(valid_tickers, desc="Scanning"):
        try:
            hist = all_data[ticker].dropna()
            if len(hist) < 185: continue
            close = hist['Close']
            curr_price = close.iloc[-1]
            ret_30d = ((curr_price / close.iloc[-30]) - 1) * 100
            ret_180d = ((curr_price / close.iloc[-180]) - 1) * 100
            
            # Trend: Standard Bullish Alignment (Price > 20 > 50)
            sma20 = close.rolling(window=20).mean().iloc[-1]
            sma50 = close.rolling(window=50).mean().iloc[-1]
            if not (curr_price > sma20 > sma50): continue
            
            # Volume: 1.3x Spike (Lowered to ensure volume leads price)
            avg_vol = hist['Volume'].tail(20).mean()
            curr_vol = hist['Volume'].iloc[-1]
            if curr_vol < (avg_vol * 1.3): continue
            
            # RSI: 35-70 (Healthy Trend)
            rsi = ta.rsi(close).iloc[-1]
            if not (35 <= rsi <= 70): continue
            
            candidates.append({
                'ticker': ticker,
                'price': curr_price,
                'ret_30d': ret_30d,
                'ret_180d': ret_180d,
                'score': ret_30d + (curr_vol/avg_vol)*5
            })
        except: continue
            
    return sorted(candidates, key=lambda x: x['score'], reverse=True)[:50]

def get_stock_news(ticker):
    try:
        news = yf.Ticker(ticker).news
        return "\n".join([n['title'] for n in news[:5]])
    except: return ""

def analyze_sentiment(ticker, headlines, info):
    if not headlines: headlines = "No major news."
    target = info.get('targetMeanPrice', 'N/A')
    prompt = f"Thesis for {ticker}. Target: {target}. News: {headlines}. Return ONLY JSON with 'sentiment', 'thesis' (2 sentences), and 'view'."
    try:
        res = subprocess.run(['ollama', 'run', OLLAMA_MODEL, prompt], capture_output=True, text=True, check=True)
        out = res.stdout.strip()
        if "{" in out: out = out[out.find("{"):out.rfind("}")+1]
        data = json.loads(out)
        return {
            "sentiment": data.get("sentiment", "Neutral"),
            "thesis": data.get("thesis", "Technical setup looks compelling."),
            "view": data.get("view", f"Target: ${target}")
        }
    except:
        return {"sentiment":"Neutral","thesis":"Trend confirms bullish structure.","view":f"Target: ${target}"}

def generate_report(top_20, next_30, recent_additions, candidates_rumor):
    rows_top = ""
    for r in top_20:
        c = "#10b981" if r.get('sentiment') == "Bullish" else "#f43f5e" if r.get('sentiment') == "Bearish" else "#94a3b8"
        rows_top += f"""
        <tr style="border-bottom: 1px solid #334155;">
            <td style="padding:12px;"><b>{r['ticker']}</b></td>
            <td style="padding:12px;">${r['price']:.2f}</td>
            <td style="padding:12px; color:#10b981;">{r['ret_30d']:.1f}%</td>
            <td style="padding:12px; color:#10b981;">{r['ret_180d']:.1f}%</td>
            <td style="padding:12px; color:{c};"><b>{r.get('sentiment','N/A')}</b></td>
            <td style="padding:12px; font-size:12px; color:#cbd5e1;">{r.get('thesis','N/A')}<br><i style="color:#38bdf8;">{r.get('view','N/A')}</i></td>
        </tr>"""

    rows_recent = ""
    for r in recent_additions:
        p30, p180, p1y = get_performance_stats(r['ticker'])
        rows_recent += f"""
        <tr style="border-bottom: 1px solid #1e293b;">
            <td style="padding:10px;"><b>{r['ticker']}</b></td>
            <td style="padding:10px; font-size:12px;">{r['date']}</td>
            <td style="padding:10px; color:#10b981;">{p1y:.1f}%</td>
            <td style="padding:10px; font-size:11px; color:#94a3b8;">Growth since mid-addition cycle.</td>
        </tr>"""

    rows_rumor = ""
    for r in candidates_rumor:
        p30, p180, p1y = get_performance_stats(r['ticker'])
        rows_rumor += f"""
        <tr style="border-bottom: 1px solid #1e293b;">
            <td style="padding:10px;"><b>{r['ticker']}</b></td>
            <td style="padding:10px; color:#f59e0b;">{r['reason']}</td>
            <td style="padding:10px; color:#10b981;">{p1y:.1f}%</td>
        </tr>"""

    watchlist_html = "".join([f"<span style='display:inline-block; width:110px; color:#94a3b8;'>{r['ticker']}</span>" for r in next_30])

    html = f"""
    <div style="font-family: Arial, sans-serif; background: #0f172a; color: white; padding: 30px;">
        <h1 style="color: #38bdf8;">Alpha Intelligence Dashboard</h1>
        
        <h2 style="color: #f1f5f9; border-left: 4px solid #38bdf8; padding-left: 10px;">Top 20 Alpha Picks</h2>
        <table style="width:100%; border-collapse:collapse; background:#1e293b; border-radius:8px; margin-bottom:30px;">
            <tr style="background:#334155; color:#94a3b8; text-align:left;">
                <th style="padding:12px;">Ticker</th><th style="padding:12px;">Price</th>
                <th style="padding:12px;">30d%</th><th style="padding:12px;">180d%</th>
                <th style="padding:12px;">AI</th><th style="padding:12px;">Thesis & Target</th>
            </tr>
            {rows_top}
        </table>

        <div style="display:flex; gap:20px;">
            <div style="flex:1;">
                <h3 style="color:#10b981;">Recent S&P 500 Additions</h3>
                <table style="width:100%; border-collapse:collapse; background:#1e293b; border-radius:8px;">
                    <tr style="background:#0f172a; color:#64748b; font-size:12px;">
                        <th style="padding:10px; text-align:left;">Ticker</th><th style="padding:10px; text-align:left;">Added</th>
                        <th style="padding:10px; text-align:left;">1Y Growth</th><th style="padding:10px; text-align:left;">Status</th>
                    </tr>
                    {rows_recent}
                </table>
            </div>
            <div style="flex:1;">
                <h3 style="color:#f59e0b;">Future Inclusion Rumors</h3>
                <table style="width:100%; border-collapse:collapse; background:#1e293b; border-radius:8px;">
                    <tr style="background:#0f172a; color:#64748b; font-size:12px;">
                        <th style="padding:10px; text-align:left;">Ticker</th><th style="padding:10px; text-align:left;">Rumor Basis</th>
                        <th style="padding:10px; text-align:left;">1Y Action</th>
                    </tr>
                    {rows_rumor}
                </table>
            </div>
        </div>

        <h3 style="color:#64748b; margin-top:30px;">Technical Watchlist (Next 30)</h3>
        <div style="background:#1e293b; padding:15px; border-radius:8px; font-size:12px;">{watchlist_html}</div>
    </div>"""
    with open("report.html", "w") as f: f.write(html)
    return html

def send_email(html):
    if not EMAIL_SENDER: return
    msg = MIMEMultipart()
    msg['From'] = f"Alpha Screener <{EMAIL_SENDER}>"
    msg['To'] = EMAIL_RECEIVER
    msg['Subject'] = f"Alpha Report: Index Changes & Top Picks - {datetime.now().strftime('%Y-%m-%d')}"
    msg.attach(MIMEText(html, 'html'))
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as s:
            s.login(EMAIL_SENDER, EMAIL_PASSWORD)
            s.send_message(msg)
        print("Email Sent.")
    except Exception as e: print(f"Email error: {e}")

def main():
    recent_additions = [
        {'ticker': 'VRT', 'date': 'Mar 2026'}, {'ticker': 'LITE', 'date': 'Mar 2026'},
        {'ticker': 'PLTR', 'date': 'Sep 2024'}, {'ticker': 'APP', 'date': 'Sep 2025'},
        {'ticker': 'HOOD', 'date': 'Sep 2025'}, {'ticker': 'COIN', 'date': 'May 2025'}
    ]
    rumors = [
        {'ticker': 'MSTR', 'reason': 'Market Cap & Profitability'},
        {'ticker': 'ANF', 'reason': 'Sector Strength & Growth'},
        {'ticker': 'CRWD', 'reason': 'Cybersecurity Leadership'},
        {'ticker': 'DKNG', 'reason': 'Revenue Scale'}
    ]

    print("Fetching Market Data...")
    tickers = sorted(list(set(get_sp500_tickers() + get_sp400_tickers() + get_sp600_tickers())))
    candidates = screen_stocks(tickers)
    
    if not candidates: return print("No tech hits.")
    
    top_20 = candidates[:20]
    next_30 = candidates[20:]
    
    print("\nApplying AI Research to Top 20...")
    final_20 = []
    for c in tqdm(top_20, desc="Deep Analysis"):
        try:
            time.sleep(1)
            stock = yf.Ticker(c['ticker'])
            info = stock.info
            analysis = analyze_sentiment(c['ticker'], get_stock_news(c['ticker']), info)
            c.update(analysis)
            final_20.append(c)
        except: final_20.append(c)
        
    html = generate_report(final_20, next_30, recent_additions, rumors)
    send_email(html)
    print("Done.")

if __name__ == "__main__":
    main()
