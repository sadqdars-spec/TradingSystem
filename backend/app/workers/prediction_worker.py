"""
Prediction worker - generates ML predictions.
"""
import asyncio
import sys
from datetime import datetime

sys.path.insert(0, '/app')

from app.config import settings


async def main():
    """Main prediction worker loop."""
    print(f"🤖 Prediction Worker Started")
    print(f"🎯 Model version: {settings.model_version}")
    
    while True:
        print(f"⏰ [{datetime.now().strftime('%H:%M:%S')}] Prediction worker running...")
        await asyncio.sleep(60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Prediction worker stopped")