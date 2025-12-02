"""Prediction endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Query
from datetime import datetime, timedelta
import random

router = APIRouter()

@router.get("/predictions", response_model=dict)
async def get_predictions():
    """Get latest predictions for all tracked symbols."""
    try:
        import sys
        sys.path.insert(0, '/app')
        from app.models.ml_system import TradingMLSystem, fetch_recent_data
        from app.config import settings
        
        # Initialize ML system
        ml_system = TradingMLSystem()
        models_loaded = ml_system.load_models()
        
        symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "BNBUSDT", "XRPUSDT"]
        data = []
        
        for sym in symbols:
            # Fetch real data from DB
            try:
                df = await fetch_recent_data(sym, settings.database_url, limit=200)
                
                if len(df) > 0:
                    latest = df.iloc[-1]
                    price = float(latest['close'])
                    
                    if models_loaded and len(df) >= 100:
                        # Generate real prediction
                        pred = ml_system.predict(df)
                        data.append(pred)
                    else:
                        # Return real price but neutral signal if no model/data
                        data.append({
                            "symbol": sym,
                            "price": price,
                            "signal": "HOLD",
                            "confidence": 0.0,
                            "probabilities": {"BUY": 0.0, "SELL": 0.0, "HOLD": 1.0},
                            "timestamp": latest.name.isoformat(),
                            "indicators": {
                                "rsi": 50.0,
                                "macd": 0.0
                            }
                        })
            except Exception as e:
                print(f"Error fetching {sym}: {e}")
                continue
                
        return {
            "success": True,
            "data": data
        }
        
    except Exception as e:
        import traceback
        print(f"Error generating predictions: {e}")
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

@router.get("/predictions/historical", response_model=List[dict])
async def get_historical_predictions(
    symbol: str,
    interval: str = "1h",
    limit: int = 100
):
    """Get historical predictions."""
    # Placeholder
    return []

@router.get("/predictions/{symbol}")
async def get_prediction(symbol: str):
    """Get latest prediction for a symbol."""
    try:
        import sys
        sys.path.insert(0, '/app')
        from app.models.ml_system import TradingMLSystem, fetch_recent_data
        from app.config import settings
        
        ml_system = TradingMLSystem()
        if not ml_system.load_models():
            return {
                "success": False,
                "message": "No trained model. Train first."
            }
        
        df = await fetch_recent_data(symbol, settings.database_url, 200)
        
        if len(df) < 100:
            return {
                "success": False,
                "message": f"Need 100+ candles. Have: {len(df)}"
            }
        
        prediction = ml_system.predict(df)
        prediction["success"] = True
        return prediction
    
    except Exception as e:
        import traceback
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

@router.get("/ohlcv")
async def get_ohlcv(
    symbol: str = Query(..., description="Trading symbol"),
    interval: str = Query("1h", description="Candle interval"),
    limit: int = Query(500, description="Number of candles")
):
    """Get OHLCV (candlestick) data for charting."""
"""Prediction endpoints."""
from typing import List, Optional
from fastapi import APIRouter, Query
from datetime import datetime, timedelta
import random

router = APIRouter()

@router.get("/predictions", response_model=dict)
async def get_predictions():
    """Get latest predictions for all tracked symbols."""
    try:
        import sys
        sys.path.insert(0, '/app')
        from app.models.ml_system import TradingMLSystem, fetch_recent_data
        from app.config import settings
        
        # Initialize ML system
        ml_system = TradingMLSystem()
        models_loaded = ml_system.load_models()
        
        symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "BNBUSDT", "XRPUSDT"]
        data = []
        
        for sym in symbols:
            # Fetch real data from DB
            try:
                df = await fetch_recent_data(sym, settings.database_url, limit=200)
                
                if len(df) > 0:
                    latest = df.iloc[-1]
                    price = float(latest['close'])
                    
                    if models_loaded and len(df) >= 100:
                        # Generate real prediction
                        pred = ml_system.predict(df)
                        data.append(pred)
                    else:
                        # Return real price but neutral signal if no model/data
                        data.append({
                            "symbol": sym,
                            "price": price,
                            "signal": "HOLD",
                            "confidence": 0.0,
                            "probabilities": {"BUY": 0.0, "SELL": 0.0, "HOLD": 1.0},
                            "timestamp": latest.name.isoformat(),
                            "indicators": {
                                "rsi": 50.0,
                                "macd": 0.0
                            }
                        })
            except Exception as e:
                print(f"Error fetching {sym}: {e}")
                continue
                
        return {
            "success": True,
            "data": data
        }
        
    except Exception as e:
        import traceback
        print(f"Error generating predictions: {e}")
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

@router.get("/predictions/historical", response_model=List[dict])
async def get_historical_predictions(
    symbol: str,
    interval: str = "1h",
    limit: int = 100
):
    """Get historical predictions."""
    # Placeholder
    return []

@router.get("/predictions/{symbol}")
async def get_prediction(symbol: str):
    """Get latest prediction for a symbol."""
    try:
        import sys
        sys.path.insert(0, '/app')
        from app.models.ml_system import TradingMLSystem, fetch_recent_data
        from app.config import settings
        
        ml_system = TradingMLSystem()
        if not ml_system.load_models():
            return {
                "success": False,
                "message": "No trained model. Train first."
            }
        
        df = await fetch_recent_data(symbol, settings.database_url, 200)
        
        if len(df) < 100:
            return {
                "success": False,
                "message": f"Need 100+ candles. Have: {len(df)}"
            }
        
        prediction = ml_system.predict(df)
        prediction["success"] = True
        return prediction
    
    except Exception as e:
        import traceback
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

@router.get("/ohlcv")
async def get_ohlcv(
    symbol: str = Query(..., description="Trading symbol"),
    interval: str = Query("1h", description="Candle interval"),
    limit: int = Query(500, description="Number of candles")
):
    """Get OHLCV (candlestick) data for charting."""
    try:
        import sys
        sys.path.insert(0, '/app')
        from app.models.ml_system import fetch_recent_data
        from app.config import settings
        
        # Fetch real data
        df = await fetch_recent_data(symbol, settings.database_url, limit=limit)
        
        # Format for Lightweight Charts
        data = []
        for index, row in df.iterrows():
            data.append({
                "time": int(index.timestamp()),
                "open": float(row['open']),
                "high": float(row['high']),
                "low": float(row['low']),
                "close": float(row['close']),
                "volume": float(row['volume'])
            })
            
        return {
            "success": True,
            "data": data,
            "symbol": symbol,
            "interval": interval
        }
    except Exception as e:
        print(f"Error fetching OHLCV for {symbol}: {e}")
        return {
            "success": False,
            "error": str(e),
            "data": []
        }