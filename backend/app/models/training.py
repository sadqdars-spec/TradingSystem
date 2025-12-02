"""
Advanced Model Training Module.
Implements Walk-Forward Validation, Hyperparameter Tuning, and Model Evaluation.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import TimeSeriesSplit
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier

class ModelTrainer:
    """
    Handles training of ML models with robust validation.
    """
    
    def __init__(self):
        self.models = {}
        self.metrics = {}
        
    def train_ensemble(self, X_train, y_train, X_test, y_test) -> Dict:
        """
        Train an ensemble of models (XGBoost, RF, GradientBoosting).
        """
        results = {}
        predictions = {}
        
        # 1. XGBoost
        xgb_model = xgb.XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            eval_metric='mlogloss'
        )
        xgb_model.fit(X_train, y_train)
        xgb_pred = xgb_model.predict(X_test)
        results['xgboost'] = xgb_model
        predictions['xgboost'] = xgb_pred
        
        # 2. Random Forest
        rf_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_split=10,
            random_state=42,
            n_jobs=-1
        )
        rf_model.fit(X_train, y_train)
        rf_pred = rf_model.predict(X_test)
        results['random_forest'] = rf_model
        predictions['random_forest'] = rf_pred
        
        # 3. Gradient Boosting
        gb_model = GradientBoostingClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.05,
            random_state=42
        )
        gb_model.fit(X_train, y_train)
        gb_pred = gb_model.predict(X_test)
        results['gradient_boosting'] = gb_model
        predictions['gradient_boosting'] = gb_pred
        
        # Ensemble Voting
        ensemble_pred = np.round(
            (xgb_pred + rf_pred + gb_pred) / 3
        ).astype(int)
        predictions['ensemble'] = ensemble_pred
        
        # Calculate Metrics
        metrics = {
            'accuracy': accuracy_score(y_test, ensemble_pred),
            'precision': precision_score(y_test, ensemble_pred, average='weighted'),
            'recall': recall_score(y_test, ensemble_pred, average='weighted'),
            'f1': f1_score(y_test, ensemble_pred, average='weighted')
        }
        
        return {
            'models': results,
            'predictions': predictions,
            'metrics': metrics
        }

    def walk_forward_validation(
        self, 
        X: np.ndarray, 
        y: np.ndarray, 
        n_splits: int = 5
    ) -> Dict:
        """
        Perform Walk-Forward Validation (TimeSeriesSplit).
        Prevents lookahead bias by training on past and testing on future.
        """
        tscv = TimeSeriesSplit(n_splits=n_splits)
        fold_metrics = []
        
        print(f"🔄 Starting Walk-Forward Validation ({n_splits} splits)...")
        
        for fold, (train_index, test_index) in enumerate(tscv.split(X)):
            X_train, X_test = X[train_index], X[test_index]
            y_train, y_test = y[train_index], y[test_index]
            
            print(f"   Fold {fold+1}: Train={len(X_train)}, Test={len(X_test)}")
            
            # Train on this fold
            result = self.train_ensemble(X_train, y_train, X_test, y_test)
            fold_metrics.append(result['metrics'])
            
        # Average metrics
        avg_metrics = {
            k: np.mean([m[k] for m in fold_metrics])
            for k in fold_metrics[0].keys()
        }
        
        print(f"✅ Walk-Forward Validation Complete. Avg Accuracy: {avg_metrics['accuracy']:.4f}")
        
        return {
            'avg_metrics': avg_metrics,
            'fold_metrics': fold_metrics
        }
