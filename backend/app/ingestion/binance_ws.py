"""
Binance WebSocket client for real-time price data.
"""
import asyncio
import json
import sys
from datetime import datetime

import websockets

sys.path.insert(0, '/app')
from app.config import settings


class BinanceWebSocket:
    """Connects to Binance WebSocket and streams live prices."""
    
    def __init__(self, symbols):
        self.symbols = [s.lower() for s in symbols]
        self.ws_url = "wss://stream.binance.com:9443/ws"
        
    async def connect(self):
        """Connect and stream data."""
        # Create stream names
        streams = [f"{symbol}@trade" for symbol in self.symbols]
        stream_url = f"{self.ws_url}/{'/'.join(streams)}"
        
        print(f"🔌 Connecting to Binance WebSocket...")
        print(f"📊 Streaming: {', '.join([s.upper() for s in self.symbols])}")
        
        async with websockets.connect(stream_url) as websocket:
            print("✅ Connected! Receiving live prices...\n")
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    
                    # Extract trade data
                    symbol = data.get('s', 'UNKNOWN')
                    price = float(data.get('p', 0))
                    quantity = float(data.get('q', 0))
                    timestamp = datetime.fromtimestamp(data['T'] / 1000)
                    
                    print(f"💰 {symbol}: ${price:,.2f} | Volume: {quantity:.4f} | {timestamp.strftime('%H:%M:%S')}")
                    
                    # TODO: Save to database here
                    # await save_to_database(symbol, price, quantity, timestamp)
                    
                except Exception as e:
                    print(f"⚠️  Error processing message: {e}")


async def main():
    """Main entry point."""
    symbols = settings.crypto_symbols or ["BTCUSDT", "ETHUSDT", "BNBUSDT"]
    
    while True:
        try:
            ws = BinanceWebSocket(symbols)
            await ws.connect()
        except Exception as e:
            print(f"❌ Connection error: {e}")
            print("🔄 Reconnecting in 5 seconds...")
            await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Stopped")