"""
Signal Engine for processing ML predictions into actionable trade setups.
Implements risk management, multi-timeframe confirmation, and signal filtering.
"""
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime

class SignalEngine:
    """
    Processes raw ML predictions into actionable trade signals.
    """
    
    def __init__(self):
        self.min_confidence = 0.65
        self.risk_reward_ratio = 2.0
    
    def process_signal(self, prediction: Dict, df: pd.DataFrame) -> Dict:
        """
        Process a raw ML prediction into a trade setup.
        
        Args:
            prediction: Raw prediction dictionary from ML system
            df: DataFrame with recent market data (for ATR, volatility)
            
        Returns:
            Enhanced signal dictionary with SL/TP and risk metrics
        """
        signal = prediction['signal']
        confidence = prediction['confidence']
        current_price = prediction['price']
        
        # Default response
        result = prediction.copy()
        result['valid'] = False
        result['reason'] = "Low confidence"
        
        # 1. Confidence Filter
        if confidence < self.min_confidence:
            return result
            
        # 2. Volatility Filter (ATR)
        atr = df['atr'].iloc[-1] if 'atr' in df.columns else current_price * 0.01
        
        # 3. Trend Filter (EMA alignment)
        # If BUY, price should be > EMA 200 (if available)
        if 'ema_200' in df.columns:
            ema_200 = df['ema_200'].iloc[-1]
            if signal == 'BUY' and current_price < ema_200:
                result['reason'] = "Counter-trend (Price < EMA 200)"
                # We might still take it if confidence is very high, but let's be conservative
                if confidence < 0.8:
                    return result
            elif signal == 'SELL' and current_price > ema_200:
                result['reason'] = "Counter-trend (Price > EMA 200)"
                if confidence < 0.8:
                    return result
        
        # 4. Risk Management (SL/TP)
        stop_loss = 0.0
        take_profit = 0.0
        
        if signal == 'BUY':
            # Stop loss below recent swing low or 2*ATR
            stop_loss = current_price - (2 * atr)
            take_profit = current_price + (2 * atr * self.risk_reward_ratio)
        elif signal == 'SELL':
            # Stop loss above recent swing high or 2*ATR
            stop_loss = current_price + (2 * atr)
            take_profit = current_price - (2 * atr * self.risk_reward_ratio)
            
        # 5. Market Structure Confirmation (SMC)
        # Check if we are in a FVG or near a Swing point
        smc_context = ""
        if 'fvg_bull' in df.columns and df['fvg_bull'].iloc[-1] == 1:
            smc_context = "Bullish FVG"
        elif 'fvg_bear' in df.columns and df['fvg_bear'].iloc[-1] == 1:
            smc_context = "Bearish FVG"
            
        # Finalize Setup
        result['valid'] = True
        result['reason'] = "Valid Setup"
        result['stop_loss'] = round(stop_loss, 2)
        result['take_profit'] = round(take_profit, 2)
        result['risk_reward'] = self.risk_reward_ratio
        result['smc_context'] = smc_context
        result['atr'] = round(atr, 2)
        
        return result

    def analyze_market_condition(self, df: pd.DataFrame) -> str:
        """
        Analyze current market condition (Trending, Ranging, Volatile).
        """
        if 'adx' not in df.columns:
            return "Unknown"
            
        adx = df['adx'].iloc[-1]
        if adx > 25:
            return "Trending"
        else:
            return "Ranging"
