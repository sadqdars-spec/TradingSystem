#!/bin/bash
# Start local development environment
# This script initializes and starts the entire trading system

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Trading System - Local Startup${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠ Warning: .env file not found${NC}"
    echo "Creating from .env.example..."
    cp .env.example .env
    echo -e "${YELLOW}Please edit .env with your API keys before continuing${NC}"
    echo "Required: BINANCE_API_KEY, SMTP_USER, SMTP_PASSWORD"
    echo ""
    read -p "Press enter to continue (or Ctrl+C to abort)..."
fi

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}✗ Docker is not running${NC}"
    echo "Please start Docker Desktop and try again"
    exit 1
fi

echo -e "${GREEN}✓ Docker is running${NC}"

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}✗ docker-compose not found${NC}"
    echo "Please install docker-compose"
    exit 1
fi

echo -e "${GREEN}✓ docker-compose found${NC}"
echo ""

# Pull latest images (optional, can be commented out)
echo "Pulling latest images..."
docker-compose pull

# Stop any running containers
echo "Stopping any existing containers..."
docker-compose down

# Start infrastructure first
echo ""
echo -e "${GREEN}Starting infrastructure services...${NC}"
docker-compose up -d timescaledb redis minio

# Wait for services to be healthy
echo "Waiting for services to be ready..."
sleep 5

# Check database health
echo -n "Checking TimescaleDB... "
until docker-compose exec -T timescaledb pg_isready -U trading_user > /dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo -e " ${GREEN}✓ Ready${NC}"

# Check Redis health
echo -n "Checking Redis... "
until docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo -e " ${GREEN}✓ Ready${NC}"

# Initialize database schema
echo ""
echo "Initializing database schema..."
docker-compose exec -T timescaledb psql -U trading_user -d trading_db <<EOF
-- Create TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Market data table (OHLCV)
CREATE TABLE IF NOT EXISTS market_data (
    id BIGSERIAL,
    symbol VARCHAR(20) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    open NUMERIC(20,8),
    high NUMERIC(20,8),
    low NUMERIC(20,8),
    close NUMERIC(20,8),
    volume NUMERIC(20,8),
    trades INTEGER,
    PRIMARY KEY (symbol, timestamp)
);

-- Convert to hypertable
SELECT create_hypertable('market_data', 'timestamp', if_not_exists => TRUE);

-- Features table
CREATE TABLE IF NOT EXISTS features (
    id BIGSERIAL,
    symbol VARCHAR(20) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    feature_data JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (symbol, timestamp)
);

SELECT create_hypertable('features', 'timestamp', if_not_exists => TRUE);

-- Predictions table
CREATE TABLE IF NOT EXISTS predictions (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    model_version VARCHAR(50),
    prediction VARCHAR(10),  -- BUY, SELL, HOLD
    probability NUMERIC(5,4),
    confidence NUMERIC(5,4),
    features JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_predictions_symbol_time ON predictions(symbol, timestamp DESC);

-- Signals table
CREATE TABLE IF NOT EXISTS signals (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    action VARCHAR(10),  -- BUY, SELL
    price NUMERIC(20,8),
    quantity NUMERIC(20,8),
    probability NUMERIC(5,4),
    confidence NUMERIC(5,4),
    metadata JSONB,
    executed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_signals_symbol_time ON signals(symbol, timestamp DESC);

-- Model registry
CREATE TABLE IF NOT EXISTS model_registry (
    id BIGSERIAL PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL,
    model_type VARCHAR(50),
    metrics JSONB,
    artifact_path TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(model_name, version)
);

-- Trading positions
CREATE TABLE IF NOT EXISTS positions (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    entry_timestamp TIMESTAMPTZ NOT NULL,
    exit_timestamp TIMESTAMPTZ,
    side VARCHAR(10),  -- LONG, SHORT
    entry_price NUMERIC(20,8),
    exit_price NUMERIC(20,8),
    quantity NUMERIC(20,8),
    pnl NUMERIC(20,8),
    status VARCHAR(20) DEFAULT 'OPEN',  -- OPEN, CLOSED
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Compression policies for time-series data (saves storage)
SELECT add_compression_policy('market_data', INTERVAL '7 days', if_not_exists => TRUE);
SELECT add_compression_policy('features', INTERVAL '14 days', if_not_exists => TRUE);

-- Retention policies (optional, removes old data)
-- SELECT add_retention_policy('market_data', INTERVAL '180 days', if_not_exists => TRUE);

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO trading_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO trading_user;

\echo 'Database initialized successfully'
EOF

echo -e "${GREEN}✓ Database schema created${NC}"

# Create MinIO bucket
echo ""
echo "Setting up MinIO bucket..."
docker-compose exec -T minio sh -c "
    mc alias set local http://localhost:9000 minioadmin minioadmin 2>/dev/null || true
    mc mb local/trading-artifacts 2>/dev/null || echo 'Bucket already exists'
    mc anonymous set download local/trading-artifacts
" > /dev/null 2>&1
echo -e "${GREEN}✓ MinIO bucket created${NC}"

# Start application services
echo ""
echo -e "${GREEN}Starting application services...${NC}"
docker-compose up -d backend ingestion_worker feature_worker prediction_worker

# Wait for backend to be healthy
echo -n "Waiting for backend API... "
max_attempts=30
attempt=0
until curl -s http://localhost:8000/health > /dev/null 2>&1; do
    echo -n "."
    sleep 2
    attempt=$((attempt+1))
    if [ $attempt -ge $max_attempts ]; then
        echo -e " ${RED}✗ Timeout${NC}"
        echo "Backend failed to start. Check logs: docker-compose logs backend"
        exit 1
    fi
done
echo -e " ${GREEN}✓ Ready${NC}"

# Start frontend
echo ""
echo -e "${GREEN}Starting frontend...${NC}"
docker-compose up -d frontend

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  ✓ Trading System Started${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "Services:"
echo "  • Frontend:    http://localhost:3000"
echo "  • API Docs:    http://localhost:8000/docs"
echo "  • Metrics:     http://localhost:8000/metrics"
echo "  • MinIO:       http://localhost:9001"
echo ""
echo "Status check:"
docker-compose ps
echo ""
echo "View logs:"
echo "  docker-compose logs -f"
echo ""
echo "Stop system:"
echo "  docker-compose down"
echo ""
echo -e "${YELLOW}⚠ Remember: This system is in PAPER TRADING mode by default${NC}"
echo -e "${YELLOW}  Edit .env to change configuration${NC}"
echo ""
echo "Next steps:"
echo "  1. ./scripts/seed-data.sh      # Load historical data"
echo "  2. ./scripts/train_and_backtest.sh  # Train models"
echo "  3. Check dashboard at http://localhost:3000"
echo ""
echo -e "${GREEN}Happy Trading! 🚀${NC}"