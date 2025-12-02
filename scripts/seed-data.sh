#!/bin/bash
# Download historical data for backtesting

set -e

echo "Downloading historical data..."

# Create data directory
mkdir -p data/sample

# Download BTC/USDT data (last 6 months)
# Using a Python script to fetch from Binance

docker-compose exec backend python -c "
import pandas as pd
from binance.client import Client
from datetime import datetime, timedelta

# Initialize client (no auth needed for historical data)
client = Client()

# Get 6 months of daily data
end_date = datetime.now()
start_date = end_date - timedelta(days=180)

print('Fetching BTC/USDT data...')
klines = client.get_historical_klines(
    'BTCUSDT',
    Client.KLINE_INTERVAL_1HOUR,
    start_date.strftime('%Y-%m-%d'),
    end_date.strftime('%Y-%m-%d')
)

# Convert to DataFrame
df = pd.DataFrame(klines, columns=[
    'timestamp', 'open', 'high', 'low', 'close', 'volume',
    'close_time', 'quote_volume', 'trades', 'taker_buy_base',
    'taker_buy_quote', 'ignore'
])

# Convert timestamp
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

# Select relevant columns
df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume', 'trades']]

# Save to CSV
df.to_csv('/data/sample/btc_usdt_6m.csv', index=False)

print(f'Downloaded {len(df)} candles')
print('Data saved to data/sample/btc_usdt_6m.csv')
"

echo "✅ Historical data downloaded successfully!"