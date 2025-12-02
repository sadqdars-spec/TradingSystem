"""
Label generation for supervised ML training.
Creates BUY/SELL/HOLD labels based on future returns.
"""
import numpy as np
import pandas as pd
from typing import Tuple


class LabelGenerator:
    """
    Generate trading labels for ML training.
    
    Methods:
    - Future returns labeling
    - Triple barrier method
    - Trend-based labeling
    """
    
    @staticmethod
    def generate_labels(
        df: pd.DataFrame,
        horizon: int = 12,  # periods ahead
        profit_threshold: float = 0.015,  # 1.5% profit target
        loss_threshold: float = 0.01,  # 1% stop loss
        method: str = 'triple_barrier'
    ) -> pd.DataFrame:
        """
        Generate labels for training.
        
        Args:
            df: DataFrame with price data
            horizon: Lookahead period
            profit_threshold: Profit taking threshold
            loss_threshold: Stop loss threshold
            method: 'simple', 'triple_barrier', or 'trend'
            
        Returns:
            DataFrame with labels added
        """
        df = df.copy()
        
        if method == 'simple':
            labels = LabelGenerator._simple_labels(df, horizon, profit_threshold)
        elif method == 'triple_barrier':
            labels = LabelGenerator._triple_barrier_labels(
                df, horizon, profit_threshold, loss_threshold
            )
        elif method == 'trend':
            labels = LabelGenerator._trend_labels(df, horizon)
        else:
            raise ValueError(f"Unknown method: {method}")
        
        df['label'] = labels
        df['label_numeric'] = df['label'].map({'BUY': 1, 'HOLD': 0, 'SELL': -1})
        
        return df
    
    @staticmethod
    def _simple_labels(
        df: pd.DataFrame,
        horizon: int,
        threshold: float
    ) -> pd.Series:
        """
        Simple labeling: BUY if price goes up > threshold, SELL if down.
        """
        future_return = df['close'].shift(-horizon) / df['close'] - 1
        
        labels = pd.Series('HOLD', index=df.index)
        labels[future_return > threshold] = 'BUY'
        labels[future_return < -threshold] = 'SELL'
        
        return labels
    
    @staticmethod
    def _triple_barrier_labels(
        df: pd.DataFrame,
        horizon: int,
        profit_threshold: float,
        loss_threshold: float
    ) -> pd.Series:
        """
        Triple barrier method: profit target, stop loss, or time-based exit.
        
        This is the most realistic method as it considers both upside and downside.
        """
        labels = pd.Series('HOLD', index=df.index)
        
        for i in range(len(df) - horizon):
            entry_price = df['close'].iloc[i]
            future_prices = df['close'].iloc[i+1:i+horizon+1]
            
            # Calculate returns
            returns = future_prices / entry_price - 1
            
            # Check if profit target hit
            if (returns >= profit_threshold).any():
                first_hit = returns[returns >= profit_threshold].index[0]
                if (returns < -loss_threshold).any():
                    first_loss = returns[returns < -loss_threshold].index[0]
                    labels.iloc[i] = 'BUY' if first_hit < first_loss else 'SELL'
                else:
                    labels.iloc[i] = 'BUY'
            
            # Check if stop loss hit
            elif (returns <= -loss_threshold).any():
                labels.iloc[i] = 'SELL'
            
            # Time-based exit
            else:
                final_return = returns.iloc[-1]
                if final_return > 0.005:  # Small profit
                    labels.iloc[i] = 'BUY'
                elif final_return < -0.005:  # Small loss
                    labels.iloc[i] = 'SELL'
                else:
                    labels.iloc[i] = 'HOLD'
        
        return labels
    
    @staticmethod
    def _trend_labels(df: pd.DataFrame, horizon: int) -> pd.Series:
        """
        Trend-based labeling using moving averages.
        """
        # Calculate trend
        sma_short = df['close'].rolling(10).mean()
        sma_long = df['close'].rolling(30).mean()
        
        # Future trend
        future_sma_short = sma_short.shift(-horizon)
        future_sma_long = sma_long.shift(-horizon)
        
        labels = pd.Series('HOLD', index=df.index)
        
        # Uptrend: short MA crosses above long MA
        uptrend = (future_sma_short > future_sma_long) & (sma_short <= sma_long)
        # Downtrend: short MA crosses below long MA  
        downtrend = (future_sma_short < future_sma_long) & (sma_short >= sma_long)
        
        labels[uptrend] = 'BUY'
        labels[downtrend] = 'SELL'
        
        return labels
    
    @staticmethod
    def get_label_distribution(df: pd.DataFrame) -> dict:
        """Get distribution of labels."""
        if 'label' not in df.columns:
            return {}
        
        counts = df['label'].value_counts()
        total = len(df)
        
        return {
            'BUY': {'count': counts.get('BUY', 0), 'pct': counts.get('BUY', 0) / total * 100},
            'HOLD': {'count': counts.get('HOLD', 0), 'pct': counts.get('HOLD', 0) / total * 100},
            'SELL': {'count': counts.get('SELL', 0), 'pct': counts.get('SELL', 0) / total * 100},
        }