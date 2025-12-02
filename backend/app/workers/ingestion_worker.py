"""
Ingestion worker - collects real-time market data from Binance.
"""
import asyncio
import json
import sys
from datetime import datetime

import websockets
import asyncpg

sys.path.insert(0, '/app')
from app.config import settings


async def save_to_database(symbol, price, volume, timestamp):
    """Save trade data to database."""
    try:
        conn = await asyncpg.connect(settings.database_url)
        
        # Insert or update current price
        await conn.execute("""
            INSERT INTO market_data (symbol, timestamp, open, high, low, close, volume, trades)
            VALUES ($1, $2, $3, $3, $3, $3, $4, 1)
            ON CONFLICT (symbol, timestamp) 
            DO UPDATE SET 
                close = $3,
                volume = market_data.volume + $4,
                trades = market_data.trades + 1
        """, symbol, timestamp.replace(second=0, microsecond=0), price, volume)
        
        await conn.close()
    except Exception as e:
        print(f"⚠️  Database error: {e}")


async def stream_binance():
    """Stream live data from Binance."""
    symbols = settings.crypto_symbols or ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
    symbols_lower = [s.lower() for s in symbols]
    
    # Build WebSocket URL
    streams = [f"{symbol}@trade" for symbol in symbols_lower]
    ws_url = f"wss://stream.binance.com:9443/ws/{'/'.join(streams)}"
    
    print(f"🔌 Connecting to Binance WebSocket...")
    print(f"📊 Monitoring: {', '.join(symbols)}")
    
    while True:
        try:
            async with websockets.connect(ws_url) as websocket:
                print("✅ Connected! Streaming live prices...\n")
                
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        
                        # Extract trade data
                        symbol = data.get('s', 'UNKNOWN')
                        price = float(data.get('p', 0))
                        quantity = float(data.get('q', 0))
                        timestamp = datetime.fromtimestamp(data['T'] / 1000)
                        
                        print(f"💰 {symbol}: ${price:,.2f} | Vol: {quantity:.4f} | {timestamp.strftime('%H:%M:%S')}")
                        
                        # Save to database
                        await save_to_database(symbol, price, quantity, timestamp)
                        
                    except json.JSONDecodeError:
                        pass
                    except Exception as e:
                        print(f"⚠️  Error: {e}")
                        
        except websockets.exceptions.WebSocketException as e:
            print(f"❌ WebSocket error: {e}")
            print("🔄 Reconnecting in 5 seconds...")
            await asyncio.sleep(5)
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            await asyncio.sleep(5)


async def main():
    """Main entry point."""
    print(f"🚀 Ingestion Worker Started")
    print(f"📊 Environment: {settings.environment}")
    print(f"💾 Database: {settings.database_url.split('@')[1] if '@' in settings.database_url else 'connected'}")
    print()
    
    await stream_binance()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Ingestion worker stopped")