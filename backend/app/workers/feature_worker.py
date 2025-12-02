"""
Feature worker - computes technical indicators.
"""
import asyncio
import sys
from datetime import datetime

sys.path.insert(0, '/app')

from app.config import settings


async def main():
    """Main feature worker loop."""
    print(f"📈 Feature Worker Started")
    
    while True:
        print(f"⏰ [{datetime.now().strftime('%H:%M:%S')}] Feature worker running...")
        await asyncio.sleep(60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Feature worker stopped")