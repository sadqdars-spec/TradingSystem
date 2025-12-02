"""
Complete ML Trading System - Production Ready
Includes: Feature Engineering, Labeling, Training, Prediction, Backtesting
Single file with everything needed for accurate trading predictions.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import asyncpg
import joblib
import json
from pathlib import Path

# Import internal modules
from app.features.advanced_indicators import AdvancedIndicators
from app.signals.engine import SignalEngine
from app.models.training import ModelTrainer

# ML Libraries
try:
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("⚠️  scikit-learn not available")


class TradingMLSystem:
    """
    Complete ML system for crypto trading predictions.
    
    Features:
    - 50+ Advanced technical indicators (SMC, Volatility, Trend)
    - Ensemble ML models (XGBoost, RF, Gradient Boosting)
    - Walk-Forward Validation
    - Signal Engine with Risk Management
    """
    
    def __init__(self, model_path: str = "/app/artifacts/models"):
        self.model_path = Path(model_path)
        self.model_path.mkdir(parents=True, exist_ok=True)
        
        self.models = {}
        self.scaler = StandardScaler()
        self.feature_names = []
        self.is_trained = False
        
        self.signal_engine = SignalEngine()
        self.trainer = ModelTrainer()
        
    # ==================== FEATURE ENGINEERING ====================
    
    def calculate_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate technical indicators using AdvancedIndicators module.
        """
        print(f"📊 Calculating advanced features for {len(df)} candles...")
        return AdvancedIndicators.calculate_all_features(df)
    
    # ==================== LABEL GENERATION ====================
    
    def generate_labels(
        self,
        df: pd.DataFrame,
        horizon: int = 12,
        profit_threshold: float = 0.02,
        loss_threshold: float = 0.015
    ) -> pd.DataFrame:
        """
        Generate BUY/SELL/HOLD labels using triple barrier method.
        """
        df = df.copy()
        
        print(f"🏷️  Generating labels with horizon={horizon}h, profit={profit_threshold:.1%}, loss={loss_threshold:.1%}")
        
        labels = []
        
        for i in range(len(df) - horizon):
            entry_price = df['close'].iloc[i]
            future_prices = df['close'].iloc[i+1:i+horizon+1]
            
            # Calculate returns
            returns = future_prices / entry_price - 1
            
            # Triple barrier method
            profit_hit = (returns >= profit_threshold).any()
            loss_hit = (returns <= -loss_threshold).any()
            
            if profit_hit and loss_hit:
                first_profit = returns[returns >= profit_threshold].index[0]
                first_loss = returns[returns <= -loss_threshold].index[0]
                label = 'BUY' if first_profit < first_loss else 'SELL'
            elif profit_hit:
                label = 'BUY'
            elif loss_hit:
                label = 'SELL'
            else:
                # Time-based exit
                final_return = returns.iloc[-1]
                if final_return > 0.005:
                    label = 'BUY'
                elif final_return < -0.005:
                    label = 'SELL'
                else:
                    label = 'HOLD'
            
            labels.append(label)
        
        # Pad with HOLD for last horizon periods
        labels.extend(['HOLD'] * horizon)
        
        df['label'] = labels
        # Use canonical numeric classes 0=SELL, 1=HOLD, 2=BUY
        df['label_numeric'] = df['label'].map({'SELL': 0, 'HOLD': 1, 'BUY': 2})
        
        return df
    
    # ==================== MODEL TRAINING ====================
    
    def train(
        self,
        df: pd.DataFrame,
        test_size: float = 0.2,
        horizon: int = 12
    ) -> Dict:
        """
        Train ensemble of ML models using Walk-Forward Validation.
        """
        print(f"\n{'='*60}")
        print(f"🚀 STARTING ADVANCED ML TRAINING")
        print(f"{'='*60}\n")
        
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn is required for training")
        
        # Step 1: Calculate features
        df = self.calculate_features(df)
        
        # Step 2: Generate labels
        df = self.generate_labels(df, horizon=horizon)
        
        # Step 3: Prepare data
        feature_cols = [col for col in df.columns if col not in [
            'open', 'high', 'low', 'close', 'volume', 'trades',
            'label', 'label_numeric', 'timestamp'
        ]]
        
        self.feature_names = feature_cols
        
        X = df[feature_cols].values
        y = df['label_numeric'].values
        
        # Remove rows with NaN
        valid_idx = ~np.isnan(X).any(axis=1) & ~np.isnan(y)
        X = X[valid_idx]
        y = y[valid_idx]
        
        print(f"📦 Training data: {X.shape[0]} samples, {X.shape[1]} features")
        
        # Step 4: Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Step 5: Walk-Forward Validation
        validation_results = self.trainer.walk_forward_validation(X_scaled, y, n_splits=5)
        
        # Step 6: Final Training (on all data)
        print("\n🎯 Training Final Ensemble on All Data...")
        # Split last portion for final test
        split_idx = int(len(X_scaled) * (1 - test_size))
        X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        final_results = self.trainer.train_ensemble(X_train, y_train, X_test, y_test)
        
        self.models = final_results['models']
        
        # Save models
        self.save_models()
        self.is_trained = True
        
        print(f"\n{'='*60}")
        print(f"✅ TRAINING COMPLETE!")
        print(f"{'='*60}\n")
        
        return {
            'validation': validation_results,
            'final_metrics': final_results['metrics']
        }
    
    # ==================== PREDICTION ====================
    
    def predict(self, df: pd.DataFrame) -> Dict:
        """
        Make predictions on new data.
        """
        if not self.is_trained and not self.models:
            raise ValueError("Model not trained. Call train() first or load_models()")
        
        # Calculate features
        df = self.calculate_features(df)
        
        # Get latest row
        latest = df.iloc[-1]
        
        # Prepare features
        X = latest[self.feature_names].values.reshape(1, -1)
        X_scaled = self.scaler.transform(X)
        
        # Get predictions from all models
        predictions = {}
        probabilities = {}
        
        for model_name, model in self.models.items():
            pred = model.predict(X_scaled)[0]
            proba = model.predict_proba(X_scaled)[0]
            
            predictions[model_name] = pred
            probabilities[model_name] = proba
        
        # Ensemble prediction
        ensemble_pred = np.round(np.mean(list(predictions.values()))).astype(int)
        ensemble_proba = np.mean([probabilities[m] for m in probabilities], axis=0)
        
        # Map to labels
        label_map = {0: 'SELL', 1: 'HOLD', 2: 'BUY'}
        signal = label_map.get(int(ensemble_pred), 'HOLD')
        confidence = float(np.max(ensemble_proba))
        
        # Construct raw prediction
        raw_prediction = {
            'timestamp': datetime.now().isoformat(),
            'signal': signal,
            'confidence': confidence,
            'price': float(latest['close']),
            'probabilities': {
                'SELL': float(ensemble_proba[0]) if len(ensemble_proba) > 0 else 0.0,
                'HOLD': float(ensemble_proba[1]) if len(ensemble_proba) > 1 else 0.0,
                'BUY': float(ensemble_proba[2]) if len(ensemble_proba) > 2 else 0.0,
            },
            'indicators': {
                'rsi_14': float(latest.get('rsi_14', 0)),
                'macd': float(latest.get('macd', 0)),
                'adx': float(latest.get('adx', 0)),
                'volume_ratio': float(latest.get('volume_ratio', 0)),
            },
            'model_votes': {
                name: label_map.get(int(pred), 'HOLD') for name, pred in predictions.items()
            }
        }
        
        # Process through Signal Engine for Risk Management & Filtering
        final_signal = self.signal_engine.process_signal(raw_prediction, df)
        
        return final_signal
    
    # ==================== SAVE/LOAD ====================
    
    def save_models(self):
        """Save trained models and scaler."""
        for name, model in self.models.items():
            path = self.model_path / f"{name}.joblib"
            joblib.dump(model, path)
            print(f"💾 Saved {name} to {path}")
        
        # Save scaler
        joblib.dump(self.scaler, self.model_path / "scaler.joblib")
        
        # Save feature names
        with open(self.model_path / "feature_names.json", 'w') as f:
            json.dump(self.feature_names, f)
        
        print(f"✅ All models saved to {self.model_path}")
    
    def load_models(self):
        """Load trained models."""
        try:
            # Load models
            for model_file in self.model_path.glob("*.joblib"):
                if model_file.stem != "scaler":
                    self.models[model_file.stem] = joblib.load(model_file)
                    print(f"📂 Loaded {model_file.stem}")
            
            # Load scaler
            self.scaler = joblib.load(self.model_path / "scaler.joblib")
            
            # Load feature names
            with open(self.model_path / "feature_names.json", 'r') as f:
                self.feature_names = json.load(f)
            
            self.is_trained = True
            print(f"✅ All models loaded from {self.model_path}")
            return True
        
        except Exception as e:
            print(f"⚠️  Could not load models: {e}")
            return False


# ==================== DATABASE INTERFACE ====================

async def fetch_training_data(
    symbol: str,
    database_url: str,
    limit: int = 10000
) -> pd.DataFrame:
    """Fetch historical data from database for training."""
    conn = await asyncpg.connect(database_url)
    
    query = """
        SELECT timestamp, open, high, low, close, volume, trades
        FROM market_data
        WHERE symbol = $1
        ORDER BY timestamp ASC
        LIMIT $2
    """
    
    rows = await conn.fetch(query, symbol, limit)
    await conn.close()
    
    df = pd.DataFrame(rows, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'trades'])
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df.set_index('timestamp', inplace=True)
    
    return df


async def fetch_recent_data(
    symbol: str,
    database_url: str,
    limit: int = 200
) -> pd.DataFrame:
    """Fetch recent data for prediction."""
    conn = await asyncpg.connect(database_url)
    
    query = """
        SELECT timestamp, open, high, low, close, volume, trades
        FROM market_data
        WHERE symbol = $1
        ORDER BY timestamp DESC
        LIMIT $2
    """
    
    rows = await conn.fetch(query, symbol, limit)
    await conn.close()
    
    df = pd.DataFrame(rows, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'trades'])
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values('timestamp')  # Sort ascending
    df.set_index('timestamp', inplace=True)
    
    return df