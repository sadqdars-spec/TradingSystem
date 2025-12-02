#!/bin/bash
# Load sample BTC/ETH data into database

echo "📊 Loading sample market data..."

docker-compose exec -T timescaledb psql -U trading_user -d trading_db << 'SQL'
-- Insert sample BTC prices (last 24 hours)
INSERT INTO market_data (symbol, timestamp, open, high, low, close, volume, trades)
VALUES 
  ('BTCUSDT', NOW() - INTERVAL '1 hour', 37000, 37200, 36900, 37100, 1500.50, 5000),
  ('BTCUSDT', NOW() - INTERVAL '2 hours', 36800, 37000, 36700, 37000, 1200.30, 4500),
  ('BTCUSDT', NOW() - INTERVAL '3 hours', 36900, 37100, 36800, 36900, 1800.75, 6000),
  ('BTCUSDT', NOW() - INTERVAL '4 hours', 37200, 37400, 37100, 37200, 2100.25, 7000),
  ('BTCUSDT', NOW() - INTERVAL '5 hours', 37100, 37300, 37000, 37200, 1650.50, 5500),
  
  ('ETHUSDT', NOW() - INTERVAL '1 hour', 2050, 2060, 2045, 2055, 800.20, 3000),
  ('ETHUSDT', NOW() - INTERVAL '2 hours', 2040, 2050, 2035, 2050, 750.40, 2800),
  ('ETHUSDT', NOW() - INTERVAL '3 hours', 2045, 2055, 2040, 2045, 900.60, 3200),
  ('ETHUSDT', NOW() - INTERVAL '4 hours', 2055, 2065, 2050, 2055, 1100.80, 3500),
  ('ETHUSDT', NOW() - INTERVAL '5 hours', 2050, 2058, 2048, 2055, 825.30, 3100),
  
  ('BNBUSDT', NOW() - INTERVAL '1 hour', 310, 312, 308, 311, 500.50, 2000),
  ('BNBUSDT', NOW() - INTERVAL '2 hours', 308, 310, 307, 310, 450.30, 1800),
  ('BNBUSDT', NOW() - INTERVAL '3 hours', 309, 311, 308, 309, 600.75, 2200),
  ('BNBUSDT', NOW() - INTERVAL '4 hours', 311, 313, 310, 311, 700.25, 2500),
  ('BNBUSDT', NOW() - INTERVAL '5 hours', 310, 312, 309, 311, 550.50, 2100)
ON CONFLICT (symbol, timestamp) DO NOTHING;

-- Show what we inserted
SELECT symbol, COUNT(*) as rows, 
       MIN(close) as min_price, 
       MAX(close) as max_price,
       SUM(volume) as total_volume
FROM market_data 
GROUP BY symbol 
ORDER BY symbol;

SELECT '✅ Sample data loaded successfully!' as status;
SQL

echo ""
echo "✅ Done! Refresh your browser to see the data."