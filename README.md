# 🚀 Institutional Alpha Stock Screener Bot

A professional-grade AI-powered stock screening engine designed to replicate the functionality of high-end financial terminals. This tool scans the S&P 1500 (S&P 500 + MidCap 400 + SmallCap 600), applies institutional technical filters, generates AI-driven investment theses using local LLMs, and tracks S&P 500 index inclusion dynamics.

## ✨ Features

*   **🔍 Multi-Index Technical Scanner**: Robustly scans over 1,500 stocks across Large, Mid, and SmallCap universes.
*   **⚖️ Institutional Grading**: Uses a strict technical ranking engine looking for "Triple Bullish Alignment":
    *   Trend: Price > 20d SMA > 50d SMA.
    *   Volume: High-conviction buying pressure (>1.3x 20-day average).
    *   Momentum: RSI optimization (35-70 range) to find strong trends that aren't yet overbought.
*   **🤖 AI Investment Thesis**: Automatically performs deep-dive sentiment analysis on the top 20 candidates using **local AI (Ollama)**.
*   **📊 S&P 500 Life-Cycle Dashboard**:
    *   **Recent Additions**: Tracks performance of stocks recently added to the S&P 500.
    *   **Future Rumors**: Tracks stocks rumored for upcoming S&P 500 inclusion based on market cap and profitability requirements.
*   **📧 Automated Daily Briefing**: Sends a beautifully formatted HTML report directly to your email.

## 🛠️ Setup Instructions

### 1. Prerequisites
*   Python 3.10+
*   [Ollama](https://ollama.com/) (for local AI analysis)
*   A Gmail account with an [App Password](https://support.google.com/accounts/answer/185833?hl=en) generated.

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/chriswiegand/StockScreenerBot.git
cd StockScreenerBot

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file in the root directory:
```env
# Email Settings
EMAIL_SENDER=your-email@gmail.com
EMAIL_PASSWORD=your-gmail-app-password
EMAIL_RECEIVER=recipient-email@gmail.com

# AI Settings
OLLAMA_MODEL=llama3.1:8b # or qwen3.5:35b-a3b for more power
```

### 4. Running the Screener
```bash
python3 screener.py
```

## 📐 Architecture

The bot follows a tiered filtering architecture to ensure data efficiency and reliability:
1.  **Stage 1: Technical Scan**: Fast batch download of technical data to find the Top 50 "High-Conviction" charts.
2.  **Stage 2: Ranking**: Candidates are scored based on 30-day performance and volume intensity.
3.  **Stage 3: Deep Research**: The Top 20 candidates undergo analyst-grade research via `yfinance` news and `Ollama` LLM to generate professional theses.
4.  **Stage 4: Automated Reporting**: Results are compiled into a dark-mode HTML template and dispatched via SMTP.

## 📈 S&P 500 Tracking
The bot includes a separate research module to track:
*   **Additions**: Stocks like Vertiv (VRT), Palantir (PLTR), and Robinhood (HOOD) to observe the "Index Effect" on growth.
*   **Candidates**: Rumored inclusions like MicroStrategy (MSTR) and CrowdStrike (CRWD) to spot pre-inclusion front-running.

---
*Disclaimer: This tool is for educational and research purposes only. Always perform your own due diligence before making investment decisions.*
