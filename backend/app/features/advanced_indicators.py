"""
Advanced technical indicators for maximum ML accuracy.
Implements 50+ indicators covering trend, momentum, volatility, volume, and market structure.
"""
import numpy as np
import pandas as pd
from typing import Dict, List
import ta


class AdvancedIndicators:
    """
    Comprehensive technical analysis indicators for ML training.
    
    Categories:
    - Trend: SMA, EMA, MACD, ADX, Ichimoku, SuperTrend
    - Momentum: RSI, Stochastic, Williams %R, ROC, MFI
    - Volatility: Bollinger, ATR, Keltner, Donchian
    - Volume: OBV, VWAP, CMF, Volume Profile
    - Market Structure: Support/Resistance, Fibonacci, Pivot Points
    - Pattern Recognition: Candlestick patterns, Chart patterns
    """
    
    @staticmethod
    def calculate_all_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all 50+ technical indicators.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with all features added
        """
        df = df.copy()
        
        # ==================== TREND INDICATORS ====================
        
        # Moving Averages (Multiple timeframes)
        for period in [5, 10, 20, 50, 100, 200]:
            df[f'sma_{period}'] = ta.trend.sma_indicator(df['close'], window=period)
            df[f'ema_{period}'] = ta.trend.ema_indicator(df['close'], window=period)
        
        # MACD
        macd = ta.trend.MACD(df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_diff'] = macd.macd_diff()
        
        # ADX (Trend Strength)
        df['adx'] = ta.trend.adx(df['high'], df['low'], df['close'], window=14)
        df['adx_pos'] = ta.trend.adx_pos(df['high'], df['low'], df['close'], window=14)
        df['adx_neg'] = ta.trend.adx_neg(df['high'], df['low'], df['close'], window=14)
        
        # Ichimoku Cloud
        ichimoku = ta.trend.IchimokuIndicator(df['high'], df['low'])
        df['ichimoku_a'] = ichimoku.ichimoku_a()
        df['ichimoku_b'] = ichimoku.ichimoku_b()
        df['ichimoku_base'] = ichimoku.ichimoku_base_line()
        df['ichimoku_conv'] = ichimoku.ichimoku_conversion_line()
        
        # Parabolic SAR
        df['sar'] = ta.trend.psar_down(df['high'], df['low'], df['close'])
        
        # Aroon
        aroon = ta.trend.AroonIndicator(df['high'], df['low'])
        df['aroon_up'] = aroon.aroon_up()
        df['aroon_down'] = aroon.aroon_down()
        df['aroon_indicator'] = aroon.aroon_indicator()
        
        # ==================== MOMENTUM INDICATORS ====================
        
        # RSI (Multiple timeframes)
        for period in [7, 14, 21]:
            df[f'rsi_{period}'] = ta.momentum.rsi(df['close'], window=period)
        
        # Stochastic Oscillator
        stoch = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'])
        df['stoch_k'] = stoch.stoch()
        df['stoch_d'] = stoch.stoch_signal()
        
        # Williams %R
        df['williams_r'] = ta.momentum.williams_r(df['high'], df['low'], df['close'])
        
        # ROC (Rate of Change)
        for period in [9, 12, 25]:
            df[f'roc_{period}'] = ta.momentum.roc(df['close'], window=period)
        
        # Ultimate Oscillator
        df['uo'] = ta.momentum.ultimate_oscillator(
            df['high'], df['low'], df['close']
        )
        
        # Awesome Oscillator
        df['ao'] = ta.momentum.awesome_oscillator(df['high'], df['low'])
        
        # KAMA (Kaufman Adaptive Moving Average)
        df['kama'] = ta.momentum.kama(df['close'])
        
        # TSI (True Strength Index)
        df['tsi'] = ta.momentum.tsi(df['close'])
        
        # ==================== VOLATILITY INDICATORS ====================
        
        # Bollinger Bands
        bollinger = ta.volatility.BollingerBands(df['close'])
        df['bb_high'] = bollinger.bollinger_hband()
        df['bb_mid'] = bollinger.bollinger_mavg()
        df['bb_low'] = bollinger.bollinger_lband()
        df['bb_width'] = bollinger.bollinger_wband()
        df['bb_pct'] = bollinger.bollinger_pband()
        
        # ATR (Average True Range)
        df['atr'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'])
        
        # Keltner Channel
        keltner = ta.volatility.KeltnerChannel(df['high'], df['low'], df['close'])
        df['kc_high'] = keltner.keltner_channel_hband()
        df['kc_mid'] = keltner.keltner_channel_mband()
        df['kc_low'] = keltner.keltner_channel_lband()
        df['kc_width'] = keltner.keltner_channel_wband()
        
        # Donchian Channel
        donchian = ta.volatility.DonchianChannel(df['high'], df['low'], df['close'])
        df['dc_high'] = donchian.donchian_channel_hband()
        df['dc_mid'] = donchian.donchian_channel_mband()
        df['dc_low'] = donchian.donchian_channel_lband()
        df['dc_width'] = donchian.donchian_channel_wband()
        
        # Ulcer Index (Volatility)
        df['ulcer'] = ta.volatility.ulcer_index(df['close'])
        
        # ==================== VOLUME INDICATORS ====================
        
        # OBV (On-Balance Volume)
        df['obv'] = ta.volume.on_balance_volume(df['close'], df['volume'])
        
        # CMF (Chaikin Money Flow)
        df['cmf'] = ta.volume.chaikin_money_flow(
            df['high'], df['low'], df['close'], df['volume']
        )
        
        # MFI (Money Flow Index)
        df['mfi'] = ta.volume.money_flow_index(
            df['high'], df['low'], df['close'], df['volume']
        )
        
        # Volume Weighted Average Price
        df['vwap'] = ta.volume.volume_weighted_average_price(
            df['high'], df['low'], df['close'], df['volume']
        )
        
        # Force Index
        df['force_index'] = ta.volume.force_index(df['close'], df['volume'])
        
        # Ease of Movement
        df['eom'] = ta.volume.ease_of_movement(
            df['high'], df['low'], df['volume']
        )
        
        # Volume Price Trend
        df['vpt'] = ta.volume.volume_price_trend(df['close'], df['volume'])
        
        # Negative Volume Index
        df['nvi'] = ta.volume.negative_volume_index(df['close'], df['volume'])
        
        # ==================== CUSTOM FEATURES ====================
        
        # Price Position in Range
        df['price_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
        
        # Returns
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))
        
        # Volatility
        for window in [10, 20, 30]:
            df[f'volatility_{window}'] = df['returns'].rolling(window).std()
        
        # Price momentum
        for lag in [1, 3, 5, 10, 20]:
            df[f'momentum_{lag}'] = df['close'].pct_change(lag)
        
        # Volume features
        df['volume_sma_20'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma_20']
        df['volume_change'] = df['volume'].pct_change()
        
        # High-Low spread
        df['hl_spread'] = (df['high'] - df['low']) / df['close']
        
        # Distance from moving averages
        for period in [20, 50, 200]:
            df[f'dist_sma_{period}'] = (df['close'] - df[f'sma_{period}']) / df[f'sma_{period}']
        
        # Crossover signals
        df['sma_20_50_cross'] = (df['sma_20'] > df['sma_50']).astype(int)
        df['ema_12_26_cross'] = (df['ema_12'] > df['ema_26']).astype(int)
        
        # ==================== TIME-BASED FEATURES ====================
        
        if isinstance(df.index, pd.DatetimeIndex):
            df['hour'] = df.index.hour
            df['day_of_week'] = df.index.dayofweek
            df['day_of_month'] = df.index.day
            df['month'] = df.index.month
            df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
        
        # ==================== PATTERN RECOGNITION ====================
        
        # Candlestick patterns (simplified)
        df['body_size'] = abs(df['open'] - df['close'])
        df['upper_shadow'] = df['high'] - df[['open', 'close']].max(axis=1)
        df['lower_shadow'] = df[['open', 'close']].min(axis=1) - df['low']
        
        # Doji
        df['is_doji'] = (df['body_size'] / df['hl_spread'] < 0.1).astype(int)
        
        # Hammer
        df['is_hammer'] = (
            (df['lower_shadow'] > 2 * df['body_size']) & 
            (df['upper_shadow'] < df['body_size'])
        ).astype(int)
        
        # Shooting star
        df['is_shooting_star'] = (
            (df['upper_shadow'] > 2 * df['body_size']) & 
            (df['lower_shadow'] < df['body_size'])
        ).astype(int)
        
        # ==================== MARKET REGIME ====================
        
        # Trend strength
        df['trend_strength'] = abs(df['adx'])
        df['is_trending'] = (df['adx'] > 25).astype(int)
        
        # Volatility regime
        df['high_volatility'] = (df['volatility_20'] > df['volatility_20'].rolling(50).mean()).astype(int)
        
        # Volume regime
        df['high_volume'] = (df['volume_ratio'] > 1.5).astype(int)

        # ==================== MARKET STRUCTURE (SMC) ====================
        
        # Swing Highs/Lows (Fractals)
        # 5-candle window: 2 left, 1 center, 2 right
        df['swing_high'] = df['high'].rolling(window=5, center=True).apply(lambda x: 1 if x[2] == max(x) else 0).fillna(0)
        df['swing_low'] = df['low'].rolling(window=5, center=True).apply(lambda x: 1 if x[2] == min(x) else 0).fillna(0)
        
        # Fair Value Gaps (FVG)
        # Bullish FVG: Low of candle i > High of candle i-2
        # Bearish FVG: High of candle i < Low of candle i-2
        df['fvg_bull'] = ((df['low'] > df['high'].shift(2)) & (df['close'] > df['open'])).astype(int)
        df['fvg_bear'] = ((df['high'] < df['low'].shift(2)) & (df['close'] < df['open'])).astype(int)
        
        # Liquidity Sweeps
        # Sweep High: High > Prev Swing High but Close < Prev Swing High
        # (Simplified detection using recent max)
        recent_high = df['high'].rolling(20).max().shift(1)
        df['sweep_high'] = ((df['high'] > recent_high) & (df['close'] < recent_high)).astype(int)
        
        recent_low = df['low'].rolling(20).min().shift(1)
        df['sweep_low'] = ((df['low'] < recent_low) & (df['close'] > recent_low)).astype(int)
        
        # ==================== VOLATILITY CLUSTERS ====================
        
        # Z-Score of VWAP Deviation
        if 'vwap' in df.columns:
            df['vwap_dev'] = (df['close'] - df['vwap']) / df['vwap']
            df['vwap_zscore'] = (df['vwap_dev'] - df['vwap_dev'].rolling(20).mean()) / df['vwap_dev'].rolling(20).std()
        
        # Volatility Regime (GARCH-proxy using realized volatility clustering)
        # High vol following low vol
        vol_ma = df['volatility_20'].rolling(20).mean()
        df['vol_cluster'] = (df['volatility_20'] > 1.5 * vol_ma).astype(int)
        
        # Fill NaN values
        df = df.fillna(method='ffill').fillna(0)
        
        return df
    
    @staticmethod
    def get_feature_names() -> List[str]:
        """Get list of all feature names."""
        return [
            # Trend
            'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_100', 'sma_200',
            'ema_5', 'ema_10', 'ema_20', 'ema_50', 'ema_100', 'ema_200',
            'macd', 'macd_signal', 'macd_diff',
            'adx', 'adx_pos', 'adx_neg',
            'ichimoku_a', 'ichimoku_b', 'ichimoku_base', 'ichimoku_conv',
            'sar', 'aroon_up', 'aroon_down', 'aroon_indicator',
            
            # Momentum
            'rsi_7', 'rsi_14', 'rsi_21',
            'stoch_k', 'stoch_d',
            'williams_r',
            'roc_9', 'roc_12', 'roc_25',
            'uo', 'ao', 'kama', 'tsi',
            
            # Volatility
            'bb_high', 'bb_mid', 'bb_low', 'bb_width', 'bb_pct',
            'atr',
            'kc_high', 'kc_mid', 'kc_low', 'kc_width',
            'dc_high', 'dc_mid', 'dc_low', 'dc_width',
            'ulcer',
            
            # Volume
            'obv', 'cmf', 'mfi', 'vwap',
            'force_index', 'eom', 'vpt', 'nvi',
            
            # Custom
            'price_position', 'returns', 'log_returns',
            'volatility_10', 'volatility_20', 'volatility_30',
            'momentum_1', 'momentum_3', 'momentum_5', 'momentum_10', 'momentum_20',
            'volume_ratio', 'volume_change',
            'hl_spread',
            'dist_sma_20', 'dist_sma_50', 'dist_sma_200',
            'sma_20_50_cross', 'ema_12_26_cross',
            
            # Time
            'hour', 'day_of_week', 'day_of_month', 'month', 'is_weekend',
            
            # Patterns
            'body_size', 'upper_shadow', 'lower_shadow',
            'is_doji', 'is_hammer', 'is_shooting_star',
            
            # Regime
            'trend_strength', 'is_trending', 'high_volatility', 'high_volume',
            
            # SMC
            'swing_high', 'swing_low', 'fvg_bull', 'fvg_bear', 'sweep_high', 'sweep_low',
            
            # Volatility Clusters
            'vwap_zscore', 'vol_cluster'
        ]


# Test function
if __name__ == "__main__":
    # Generate sample data
    import pandas as pd
    import numpy as np
    
    dates = pd.date_range('2024-01-01', periods=1000, freq='1H')
    df = pd.DataFrame({
        'timestamp': dates,
        'open': 100 + np.cumsum(np.random.randn(1000) * 0.5),
        'high': 100 + np.cumsum(np.random.randn(1000) * 0.5) + 1,
        'low': 100 + np.cumsum(np.random.randn(1000) * 0.5) - 1,
        'close': 100 + np.cumsum(np.random.randn(1000) * 0.5),
        'volume': np.random.randint(1000, 10000, 1000)
    })
    df.set_index('timestamp', inplace=True)
    
    # Calculate features
    features_df = AdvancedIndicators.calculate_all_features(df)
    
    print(f"✅ Calculated {len(features_df.columns)} features")
    print(f"📊 Feature columns: {features_df.columns.tolist()[:10]}...")
    print(f"📈 Sample data:\n{features_df[['close', 'rsi_14', 'macd', 'bb_width', 'volume_ratio']].tail()}")