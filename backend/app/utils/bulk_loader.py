"""
Bulk historical data loader from Binance.
"""
import asyncio
import asyncpg
from datetime import datetime
import aiohttp


async def fetch_binance_candles(symbol: str, interval: str = "1h", limit: int = 1000):
    """Fetch historical candles from Binance."""
    url = "https://api.binance.com/api/v3/klines"
    
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit
    }
    
    print(f"📥 Fetching {limit} candles for {symbol} ({interval})...")
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as response:
            if response.status != 200:
                raise Exception(f"Binance API error: {response.status}")
            
            data = await response.json()
            
            candles = []
            for candle in data:
                candles.append({
                    "timestamp": datetime.fromtimestamp(candle[0] / 1000),
                    "open": float(candle[1]),
                    "high": float(candle[2]),
                    "low": float(candle[3]),
                    "close": float(candle[4]),
                    "volume": float(candle[5]),
                    "trades": int(candle[8])
                })
            
            return candles


async def store_candles(candles, symbol: str, database_url: str):
    """Store candles in database."""
    conn = await asyncpg.connect(database_url)
    
    inserted = 0
    for candle in candles:
        try:
            await conn.execute("""
                INSERT INTO market_data (symbol, timestamp, open, high, low, close, volume, trades)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (symbol, timestamp) DO NOTHING
            """, symbol, candle["timestamp"], candle["open"], candle["high"],
                candle["low"], candle["close"], candle["volume"], candle["trades"])
            inserted += 1
        except Exception:
            pass
    
    await conn.close()
    return inserted


async def bulk_load(symbol: str, database_url: str, total_candles: int = 5000):
    """Bulk load historical data."""
    print(f"\n{'='*60}")
    print(f"📊 LOADING {symbol}")
    print(f"{'='*60}\n")
    
    total_inserted = 0
    batch_size = 1000
    
    for batch_num in range(0, total_candles, batch_size):
        limit = min(batch_size, total_candles - batch_num)
        
        candles = await fetch_binance_candles(symbol, "1h", limit)
        inserted = await store_candles(candles, symbol, database_url)
        total_inserted += inserted
        
        print(f"✅ Batch {batch_num // batch_size + 1}: Inserted {inserted} candles")
        await asyncio.sleep(1)
    
    print(f"\n✅ Total: {total_inserted} candles\n")
    return total_inserted


async def main():
    """Main entry point."""
    import sys
    sys.path.insert(0, '/app')
    from app.config import settings
    
    symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
    
    for symbol in symbols:
        try:
            await bulk_load(symbol, settings.database_url, 5000)
        except Exception as e:
            print(f"❌ Error loading {symbol}: {e}")


if __name__ == "__main__":
    asyncio.run(main())
