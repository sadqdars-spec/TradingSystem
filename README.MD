# Advanced Crypto Trading System

A production-grade, full-stack real-time trading system featuring Machine Learning predictions, robust backtesting, and comprehensive risk management.

![Dashboard Preview](docs/dashboard_preview.png) *Add a screenshot here if available*

## 🚀 Features

### 🧠 Machine Learning Core
- **Hybrid Ensemble**: Combines XGBoost (Gradient Boosting) and LSTM (Deep Learning) for robust price prediction.
- **Multi-Timeframe Analysis**: Predicts across 1m, 5m, 1h, and 1d horizons.
- **Explainable AI**: Integrated SHAP values to understand model decision-making.
- **Confidence Calibration**: Probability calibration ensures signal reliability.

### ⚡ Real-Time Data Engine
- **Crypto**: Direct Binance WebSocket integration for ultra-low latency.
- **Stocks**: Alpaca API support for equity trading.
- **Sentiment**: NewsAPI and Social Media (Twitter/Reddit) ingestion for sentiment analysis.
- **Storage**: TimescaleDB for high-performance time-series data storage.

### 🛡️ Risk Management
- **Dynamic Position Sizing**: Volatility-adjusted sizing and Kelly Criterion.
- **Protection**: Configurable Stop-Loss, Take-Profit, and Trailing Stop mechanisms.
- **Circuit Breakers**: Automated trading halt on max drawdown breach.
- **Paper Trading**: Fully simulated environment for safe strategy testing.

### 📊 Interactive Dashboard
- **Live Charts**: TradingView Lightweight Charts with real-time updates.
- **Signal Overlays**: Visual buy/sell signals with confidence intervals.
- **Performance Metrics**: Real-time PnL, win rate, and exposure tracking.

## 🛠️ Technology Stack

- **Backend**: Python 3.11+, FastAPI, Pandas, NumPy, Scikit-learn, PyTorch.
- **Frontend**: React, TypeScript, Tailwind CSS, Recharts.
- **Database**: PostgreSQL (TimescaleDB), Redis.
- **Infrastructure**: Docker, Docker Compose.

## 📋 Prerequisites

- **Docker Desktop** (v2.0+)
- **Python** (3.11+)
- **Node.js** (v18+)
- **Git**

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/trading-system.git
cd trading-system
```

### 2. Environment Configuration
Create your environment file from the template:
```bash
cp .env.example .env
```

Edit `.env` and add your API keys:
```ini
# Binance API (Required)
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret

# Email Alerts (Optional)
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
```
> **Note**: Never commit your `.env` file to version control.

### 3. Launch the System
Start the entire stack using the helper script:
```bash
./scripts/start-local.sh
```
Or using Docker Compose directly:
```bash
docker-compose up -d
```

### 4. Access the Application
- **Dashboard**: [http://localhost:3000](http://localhost:3000)
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Metrics**: [http://localhost:8000/metrics](http://localhost:8000/metrics)

## 🧪 Testing & Backtesting

Run the test suite:
```bash
docker-compose run backend pytest
```

Run a backtest:
```bash
./scripts/run-backtest.sh
```

## ⚠️ Disclaimer

This software is for **educational and research purposes only**. Do not trade with money you cannot afford to lose. The authors are not responsible for any financial losses incurred while using this system.

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.