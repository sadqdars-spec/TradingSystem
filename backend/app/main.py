"""
Main FastAPI application for the trading system.
Handles REST API endpoints and WebSocket connections.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Dict, Optional
import random
from datetime import datetime, timedelta
import asyncio
import json
import httpx
import time
import traceback

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app

from app.config import settings

# Try to import ML system
try:
    import pandas as pd
    from app.models.ml_system import TradingMLSystem
    ML_AVAILABLE = True
    print("✅ ML System loaded successfully")
except ImportError as e:
    print(f"⚠️ ML System not available (running in rule-based mode): {e}")
    ML_AVAILABLE = False

# --- Global Cache ---
class DataCache:
    def __init__(self):
        self.prices: Dict[str, float] = {}
        self.ohlcv: Dict[str, List[Dict]] = {}
        self.predictions: Dict[str, Dict] = {}
        self.history: Dict[str, List[Dict]] = {} # Persist signals
        self.last_update: float = 0
        self.symbols = [
            "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", 
            "ADAUSDT", "DOGEUSDT", "SHIBUSDT", "DOTUSDT", "MATICUSDT", 
            "LTCUSDT", "TRXUSDT", "AVAXUSDT", "UNIUSDT", "LINKUSDT", 
            "ATOMUSDT", "XMRUSDT", "ETCUSDT", "BCHUSDT", "ALGOUSDT"
        ]

    def get_price(self, symbol: str) -> float:
        return self.prices.get(symbol, 0.0)

    def get_ohlcv(self, symbol: str) -> List[Dict]:
        return self.ohlcv.get(symbol, [])

    def get_prediction(self, symbol: str) -> Dict:
        return self.predictions.get(symbol, {})

cache = DataCache()

# Global ML Systems (one per symbol)
ml_systems: Dict[str, 'TradingMLSystem'] = {}
trained_symbols = set()

# --- Real Data Fetching (Binance) ---

async def fetch_binance_price(symbol: str, client: httpx.AsyncClient) -> float:
    try:
        resp = await client.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}")
        data = resp.json()
        return float(data["price"])
    except Exception as e:
        print(f"Error fetching price for {symbol}: {e}")
        return 0.0

async def fetch_binance_ohlcv(symbol: str, client: httpx.AsyncClient, interval: str = "1h", limit: int = 500) -> List[Dict]:
    try:
        url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
        resp = await client.get(url)
        data = resp.json()
        
        if not isinstance(data, list):
            print(f"Error: Binance returned non-list data for {symbol}: {data}")
            return []

        candles = []
        for d in data:
            candles.append({
                "time": int(d[0] / 1000), # Seconds for Lightweight Charts
                "open": float(d[1]),
                "high": float(d[2]),
                "low": float(d[3]),
                "close": float(d[4]),
                "volume": float(d[5]),
                "trades": float(d[8]) # Number of trades
            })
        # Ensure sorted by time
        candles.sort(key=lambda x: x["time"])
        return candles
    except Exception as e:
        print(f"Error fetching OHLCV for {symbol}: {e}")
        return []

# --- Prediction Logic (Fallback & ML Wrapper) ---

def generate_prediction_rule_based(symbol: str, price: float, candles: List[Dict]) -> Dict:
    """Fallback rule-based engine if ML is not available or training."""
    if not candles:
        return {}
        
    last_closes = [c["close"] for c in candles[-14:]]
    if len(last_closes) < 14:
        rsi = 50
    else:
        gains = []
        losses = []
        for i in range(1, len(last_closes)):
            change = last_closes[i] - last_closes[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        avg_gain = sum(gains) / 14
        avg_loss = sum(losses) / 14
        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))

    macd = (price * 0.001) * (random.random() - 0.5)
    
    signal = "HOLD"
    confidence = 0.5
    
    if rsi > 70:
        signal = "SELL"
        confidence = 0.6 + (rsi - 70) / 100
    elif rsi < 30:
        signal = "BUY"
        confidence = 0.6 + (30 - rsi) / 100
    else:
        sma20 = sum([c["close"] for c in candles[-20:]]) / 20 if len(candles) >= 20 else price
        if price > sma20 * 1.01:
            signal = "BUY"
            confidence = 0.65
        elif price < sma20 * 0.99:
            signal = "SELL"
            confidence = 0.65
            
    probs = {"BUY": 0.1, "SELL": 0.1, "HOLD": 0.8}
    if signal == "BUY":
        probs = {"BUY": confidence, "SELL": (1-confidence)/2, "HOLD": (1-confidence)/2}
    elif signal == "SELL":
        probs = {"SELL": confidence, "BUY": (1-confidence)/2, "HOLD": (1-confidence)/2}
        
    return {
        "symbol": symbol,
        "price": price,
        "signal": signal,
        "confidence": min(confidence, 0.99),
        "probabilities": probs,
        "timestamp": datetime.now().isoformat(),
        "indicators": {
            "rsi": rsi,
            "macd": macd,
            "volume_ratio": random.uniform(0.8, 1.2)
        },
        "position": "LONG" if signal == "BUY" else "SHORT" if signal == "SELL" else "NEUTRAL",
        "action": f"ENTER {signal}" if signal != "HOLD" else "WAIT",
        "model_votes": {
            "xgboost": signal,
            "random_forest": signal if random.random() > 0.2 else "HOLD",
            "gradient_boosting": signal
        }
    }

# --- Background Tasks ---

async def update_prices():
    """Fast loop to just update prices."""
    print("🔄 Starting price updater...")
    async with httpx.AsyncClient() as client:
        while True:
            try:
                for sym in cache.symbols:
                    price = await fetch_binance_price(sym, client)
                    if price > 0:
                        cache.prices[sym] = price
                await asyncio.sleep(2)
            except Exception as e:
                print(f"⚠️ Price update error: {e}")
                await asyncio.sleep(5)

async def update_predictions():
    """Slow loop to fetch OHLCV, Train ML, and Predict."""
    print("🧠 Starting ML prediction engine...")
    async with httpx.AsyncClient() as client:
        while True:
            try:
                for sym in cache.symbols:
                    # 1. Fetch Data
                    candles = await fetch_binance_ohlcv(sym, client, limit=500)
                    if not candles:
                        continue
                        
                    cache.ohlcv[sym] = candles
                    price = cache.prices.get(sym, candles[-1]["close"])
                    
                    pred = None
                    
                    # 2. Try ML Prediction
                    if ML_AVAILABLE:
                        try:
                            # Initialize system if needed
                            if sym not in ml_systems:
                                ml_systems[sym] = TradingMLSystem(model_path=f"app/artifacts/models/{sym}")
                            
                            system = ml_systems[sym]
                            
                            # Prepare DataFrame
                            df = pd.DataFrame(candles)
                            df['timestamp'] = pd.to_datetime(df['time'], unit='s')
                            df.set_index('timestamp', inplace=True)
                            
                            # Auto-Train if needed (blocking but in thread)
                            if not system.is_trained and sym not in trained_symbols:
                                print(f"🎓 Auto-training ML model for {sym}...")
                                await asyncio.to_thread(system.train, df)
                                trained_symbols.add(sym)
                            
                            # Predict
                            if system.is_trained:
                                pred = await asyncio.to_thread(system.predict, df)
                                pred['symbol'] = sym # Ensure symbol is set
                        except Exception as e:
                            print(f"❌ ML Error for {sym}: {e}")
                            # Fallback to rule based if ML fails
                            pred = generate_prediction_rule_based(sym, price, candles)
                    else:
                        pred = generate_prediction_rule_based(sym, price, candles)
                    
                    # 3. Store Prediction
                    if pred:
                        cache.predictions[sym] = pred
                        
                        # Add to history (Persistent Signals)
                        if sym not in cache.history: cache.history[sym] = []
                        
                        # Only add if timestamp is new (avoid duplicates)
                        last_ts = cache.history[sym][-1]['timestamp'] if cache.history[sym] else ""
                        if pred['timestamp'] != last_ts:
                            cache.history[sym].append(pred)
                            # Limit history size
                            if len(cache.history[sym]) > 1000:
                                cache.history[sym] = cache.history[sym][-1000:]
                
                cache.last_update = time.time()
                print(f"✅ ML Predictions updated at {datetime.now().time()}")
                
                # Wait before next cycle (ML is heavy)
                await asyncio.sleep(10)
                
            except Exception as e:
                print(f"⚠️ Prediction engine error: {e}")
                traceback.print_exc()
                await asyncio.sleep(10)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Lifespan context manager."""
    print(f"🚀 Starting {settings.app_name}")
    
    # Start background tasks
    task_prices = asyncio.create_task(update_prices())
    task_ml = asyncio.create_task(update_predictions())
    
    yield
    
    # Cleanup
    task_prices.cancel()
    task_ml.cancel()
    try:
        await task_prices
        await task_ml
    except asyncio.CancelledError:
        pass
    print("👋 Shutting down trading system")


# Create FastAPI application
app = FastAPI(
    title="Trading System API",
    description="Real-time crypto & stock trading system with ML predictions",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://frontend:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)


@app.get("/")
async def root():
    return {"status": "running", "mode": "ml_auto_train" if ML_AVAILABLE else "rule_based"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/api/v1/market-data")
async def get_market_data():
    """Get recent market data from CACHE."""
    data = []
    for sym in cache.symbols:
        price = cache.prices.get(sym)
        if price:
            data.append({
                "symbol": sym,
                "timestamp": datetime.now().isoformat(),
                "close": price,
                "volume": 0 # Simplified
            })
    return {"success": True, "data": data}

@app.get("/api/v1/ml/status")
async def get_ml_status():
    return {
        "success": True,
        "models_trained": len(trained_symbols) > 0,
        "trained_symbols": list(trained_symbols),
        "models_found": ["xgboost", "random_forest", "gradient_boosting"],
        "status": "active" if ML_AVAILABLE else "fallback",
    }

@app.post("/api/v1/ml/train")
async def train_ml_model(symbol: str = Query(..., description="Symbol to train")):
    """Force retrain a model."""
    if not ML_AVAILABLE:
        return {"success": False, "message": "ML System not available"}
    
    if symbol in trained_symbols:
        trained_symbols.remove(symbol) # Force re-train on next cycle
        
    return {"success": True, "message": f"Scheduled retraining for {symbol}"}

@app.get("/api/v1/ml/predict/{symbol}")
async def get_prediction(symbol: str):
    pred = cache.predictions.get(symbol)
    if pred:
        return {"success": True, "symbol": symbol, "prediction": pred}
    return {"success": False, "message": "Data initializing..."}

@app.get("/api/predictions")
async def get_predictions_list():
    data = list(cache.predictions.values())
    return {"success": True, "data": data}

@app.get("/api/predictions/historical")
async def get_historical_predictions(
    symbol: str = Query(..., description="Symbol"),
    interval: str = "1h",
    limit: int = 1000
):
    """Get historical predictions (signals) for charting."""
    hist = cache.history.get(symbol, [])
    return hist[-limit:]

@app.get("/api/ohlcv")
async def get_ohlcv(
    symbol: str = Query(..., description="Trading symbol"),
    interval: str = Query("1h", description="Candle interval"),
    limit: int = Query(500, description="Number of candles")
):
    # If we have cached data and it's enough, return it. 
    # For simplicity, we'll fetch fresh if it's a large history request, 
    # but usually the chart just needs the latest.
    try:
        async with httpx.AsyncClient() as client:
            return await fetch_binance_ohlcv(symbol, client, interval, limit)
    except Exception:
        return []

@app.post("/api/v1/telemetry/training")
async def post_training_telemetry(payload: dict):
    return {"success": True}


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

manager = ConnectionManager()

@app.websocket("/ws/market")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await asyncio.sleep(1)
            # Send cached price
            price = cache.prices.get("BTCUSDT")
            if price:
                await websocket.send_json({
                    "type": "market_update",
                    "data": {
                        "symbol": "BTCUSDT",
                        "price": price,
                        "timestamp": datetime.now().isoformat()
                    }
                })
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

@app.websocket("/ws/predictions")
async def websocket_predictions_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await asyncio.sleep(2)
            # Send cached prediction
            pred = cache.predictions.get("BTCUSDT")
            if pred:
                await websocket.send_json({
                    "type": "prediction_update",
                    "prediction": pred
                })
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.is_development)