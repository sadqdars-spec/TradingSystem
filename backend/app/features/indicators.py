"""
Technical indicators computation module.
Implements 20+ indicators for feature engineering with robust error handling.
All functions are vectorized using pandas/numpy for performance.
"""
from typing import Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats


class TechnicalIndicators:
    """
    Computes technical indicators for trading signals.
    
    Design rationale:
    - All methods are static for easy testing and reuse
    - Vectorized operations for performance (handles 1M+ candles)
    - Returns NaN for insufficient data rather than raising errors
    - Uses pandas Series for consistent API
    """
    
    @staticmethod
    def sma(prices: pd.Series, period: int = 20) -> pd.Series:
        """
        Simple Moving Average.
        
        Args:
            prices: Price series
            period: Window size
            
        Returns:
            SMA series
        """
        return prices.rolling(window=period, min_periods=period).mean()
    
    @staticmethod
    def ema(prices: pd.Series, period: int = 20) -> pd.Series:
        """
        Exponential Moving Average.
        More weight to recent prices compared to SMA.
        
        Args:
            prices: Price series
            period: Window size
            
        Returns:
            EMA series
        """
        return prices.ewm(span=period, adjust=False, min_periods=period).mean()
    
    @staticmethod
    def rsi(prices: pd.Series, period: int = 14) -> pd.Series:
        """
        Relative Strength Index (0-100).
        Momentum oscillator measuring speed and magnitude of price changes.
        
        RSI > 70: Overbought
        RSI < 30: Oversold
        
        Args:
            prices: Price series
            period: Lookback period (typically 14)
            
        Returns:
            RSI series
        """
        delta = prices.diff()
        
        # Separate gains and losses
        gains = delta.where(delta > 0, 0.0)
        losses = -delta.where(delta < 0, 0.0)
        
        # Calculate exponential moving average of gains and losses
        avg_gains = gains.ewm(span=period, adjust=False, min_periods=period).mean()
        avg_losses = losses.ewm(span=period, adjust=False, min_periods=period).mean()
        
        # Calculate RS and RSI
        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def macd(
        prices: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Moving Average Convergence Divergence.
        Trend-following momentum indicator.
        
        Returns:
            - MACD line: Fast EMA - Slow EMA
            - Signal line: EMA of MACD line
            - Histogram: MACD - Signal
        """
        ema_fast = TechnicalIndicators.ema(prices, fast)
        ema_slow = TechnicalIndicators.ema(prices, slow)
        
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    @staticmethod
    def bollinger_bands(
        prices: pd.Series,
        period: int = 20,
        std_dev: float = 2.0
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Bollinger Bands: volatility indicator.
        
        Returns:
            - Upper band: SMA + (std_dev * volatility)
            - Middle band: SMA
            - Lower band: SMA - (std_dev * volatility)
        """
        middle_band = TechnicalIndicators.sma(prices, period)
        rolling_std = prices.rolling(window=period, min_periods=period).std()
        
        upper_band = middle_band + (rolling_std * std_dev)
        lower_band = middle_band - (rolling_std * std_dev)
        
        return upper_band, middle_band, lower_band
    
    @staticmethod
    def atr(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        """
        Average True Range: measures market volatility.
        
        TR = max(high - low, abs(high - prev_close), abs(low - prev_close))
        ATR = EMA of TR
        
        Args:
            high: High prices
            low: Low prices
            close: Close prices
            period: Lookback period
            
        Returns:
            ATR series
        """
        prev_close = close.shift(1)
        
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.ewm(span=period, adjust=False, min_periods=period).mean()
        
        return atr
    
    @staticmethod
    def vwap(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        volume: pd.Series
    ) -> pd.Series:
        """
        Volume Weighted Average Price.
        Cumulative intraday indicator (resets each day).
        
        VWAP = Σ(Price * Volume) / Σ(Volume)
        where Price = (High + Low + Close) / 3
        
        Args:
            high, low, close: Price series
            volume: Volume series
            
        Returns:
            VWAP series
        """
        typical_price = (high + low + close) / 3
        
        # Group by date for intraday VWAP
        if isinstance(close.index, pd.DatetimeIndex):
            date_group = close.index.date
            vwap = (
                (typical_price * volume).groupby(date_group).cumsum()
                / volume.groupby(date_group).cumsum()
            )
        else:
            # If no datetime index, compute cumulative
            vwap = (typical_price * volume).cumsum() / volume.cumsum()
        
        return vwap
    
    @staticmethod
    def stochastic(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        k_period: int = 14,
        d_period: int = 3
    ) -> Tuple[pd.Series, pd.Series]:
        """
        Stochastic Oscillator: momentum indicator (0-100).
        
        %K = (Close - Low_n) / (High_n - Low_n) * 100
        %D = SMA of %K
        
        Returns:
            - %K line (fast)
            - %D line (slow, signal)
        """
        lowest_low = low.rolling(window=k_period, min_periods=k_period).min()
        highest_high = high.rolling(window=k_period, min_periods=k_period).max()
        
        k_line = 100 * (close - lowest_low) / (highest_high - lowest_low)
        d_line = k_line.rolling(window=d_period, min_periods=d_period).mean()
        
        return k_line, d_line
    
    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        On-Balance Volume: momentum indicator using volume flow.
        
        OBV increases when close > prev_close
        OBV decreases when close < prev_close
        
        Args:
            close: Close prices
            volume: Volume series
            
        Returns:
            OBV series
        """
        price_change = close.diff()
        
        # Volume is positive if price increased, negative if decreased
        signed_volume = volume.copy()
        signed_volume[price_change < 0] = -volume
        signed_volume[price_change == 0] = 0
        
        obv = signed_volume.cumsum()
        return obv
    
    @staticmethod
    def roc(prices: pd.Series, period: int = 12) -> pd.Series:
        """
        Rate of Change: momentum indicator.
        
        ROC = ((Close - Close_n) / Close_n) * 100
        
        Args:
            prices: Price series
            period: Lookback period
            
        Returns:
            ROC percentage
        """
        roc = ((prices - prices.shift(period)) / prices.shift(period)) * 100
        return roc
    
    @staticmethod
    def williams_r(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        """
        Williams %R: momentum indicator (-100 to 0).
        
        %R = (Highest_High - Close) / (Highest_High - Lowest_Low) * -100
        
        %R > -20: Overbought
        %R < -80: Oversold
        
        Returns:
            Williams %R series
        """
        highest_high = high.rolling(window=period, min_periods=period).max()
        lowest_low = low.rolling(window=period, min_periods=period).min()
        
        williams_r = ((highest_high - close) / (highest_high - lowest_low)) * -100
        return williams_r
    
    @staticmethod
    def adx(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        """
        Average Directional Index: trend strength indicator (0-100).
        
        ADX > 25: Strong trend
        ADX < 20: Weak trend
        
        This is a simplified implementation.
        
        Returns:
            ADX series
        """
        # Calculate +DM and -DM
        up_move = high.diff()
        down_move = -low.diff()
        
        plus_dm = pd.Series(0.0, index=high.index)
        minus_dm = pd.Series(0.0, index=high.index)
        
        plus_dm[(up_move > down_move) & (up_move > 0)] = up_move
        minus_dm[(down_move > up_move) & (down_move > 0)] = down_move
        
        # Calculate ATR
        atr = TechnicalIndicators.atr(high, low, close, period)
        
        # Calculate smoothed +DI and -DI
        plus_di = 100 * (plus_dm.ewm(span=period).mean() / atr)
        minus_di = 100 * (minus_dm.ewm(span=period).mean() / atr)
        
        # Calculate DX and ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.ewm(span=period).mean()
        
        return adx
    
    @staticmethod
    def realized_volatility(
        returns: pd.Series,
        period: int = 20
    ) -> pd.Series:
        """
        Realized volatility: standard deviation of returns.
        
        Args:
            returns: Return series (not log returns)
            period: Window for computing volatility
            
        Returns:
            Volatility series (annualized if daily returns)
        """
        volatility = returns.rolling(window=period, min_periods=period).std()
        
        # Annualize if we assume these are daily returns
        # For intraday, adjust the factor accordingly
        volatility_annualized = volatility * np.sqrt(252)
        
        return volatility_annualized
    
    @staticmethod
    def momentum(prices: pd.Series, period: int = 10) -> pd.Series:
        """
        Momentum: raw price change over period.
        
        Momentum = Close - Close_n
        
        Args:
            prices: Price series
            period: Lookback period
            
        Returns:
            Momentum series
        """
        return prices.diff(period)
    
    @staticmethod
    def supertrend(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 10,
        multiplier: float = 3.0
    ) -> Tuple[pd.Series, pd.Series]:
        """
        Supertrend: trend following indicator.
        
        Returns:
            - Supertrend line
            - Direction (1 for uptrend, -1 for downtrend)
        """
        atr = TechnicalIndicators.atr(high, low, close, period)
        hl_avg = (high + low) / 2
        
        # Calculate basic bands
        upper_band = hl_avg + (multiplier * atr)
        lower_band = hl_avg - (multiplier * atr)
        
        # Initialize supertrend and direction
        supertrend = pd.Series(0.0, index=close.index)
        direction = pd.Series(1, index=close.index)
        
        for i in range(1, len(close)):
            # Update bands
            if close.iloc[i] > upper_band.iloc[i-1]:
                direction.iloc[i] = 1
            elif close.iloc[i] < lower_band.iloc[i-1]:
                direction.iloc[i] = -1
            else:
                direction.iloc[i] = direction.iloc[i-1]
            
            # Set supertrend based on direction
            if direction.iloc[i] == 1:
                supertrend.iloc[i] = lower_band.iloc[i]
            else:
                supertrend.iloc[i] = upper_band.iloc[i]
        
        return supertrend, direction
    
    @staticmethod
    def compute_all_features(
        df: pd.DataFrame,
        price_col: str = 'close',
        volume_col: str = 'volume'
    ) -> pd.DataFrame:
        """
        Compute all technical indicators for a dataframe.
        
        Expected columns: open, high, low, close, volume
        
        Args:
            df: OHLCV dataframe
            price_col: Column name for close price
            volume_col: Column name for volume
            
        Returns:
            DataFrame with additional feature columns
        """
        features = df.copy()
        
        # Price-based indicators
        features['sma_20'] = TechnicalIndicators.sma(df[price_col], 20)
        features['sma_50'] = TechnicalIndicators.sma(df[price_col], 50)
        features['ema_12'] = TechnicalIndicators.ema(df[price_col], 12)
        features['ema_26'] = TechnicalIndicators.ema(df[price_col], 26)
        
        # RSI
        features['rsi_14'] = TechnicalIndicators.rsi(df[price_col], 14)
        
        # MACD
        macd_line, signal_line, histogram = TechnicalIndicators.macd(df[price_col])
        features['macd'] = macd_line
        features['macd_signal'] = signal_line
        features['macd_hist'] = histogram
        
        # Bollinger Bands
        bb_upper, bb_middle, bb_lower = TechnicalIndicators.bollinger_bands(df[price_col])
        features['bb_upper'] = bb_upper
        features['bb_middle'] = bb_middle
        features['bb_lower'] = bb_lower
        features['bb_width'] = (bb_upper - bb_lower) / bb_middle
        
        # ATR
        features['atr_14'] = TechnicalIndicators.atr(
            df['high'], df['low'], df[price_col], 14
        )
        
        # VWAP
        features['vwap'] = TechnicalIndicators.vwap(
            df['high'], df['low'], df[price_col], df[volume_col]
        )
        
        # Stochastic
        stoch_k, stoch_d = TechnicalIndicators.stochastic(
            df['high'], df['low'], df[price_col]
        )
        features['stoch_k'] = stoch_k
        features['stoch_d'] = stoch_d
        
        # OBV
        features['obv'] = TechnicalIndicators.obv(df[price_col], df[volume_col])
        
        # ROC
        features['roc_12'] = TechnicalIndicators.roc(df[price_col], 12)
        
        # Williams %R
        features['williams_r'] = TechnicalIndicators.williams_r(
            df['high'], df['low'], df[price_col]
        )
        
        # ADX
        features['adx_14'] = TechnicalIndicators.adx(
            df['high'], df['low'], df[price_col], 14
        )
        
        # Returns and volatility
        features['returns'] = df[price_col].pct_change()
        features['log_returns'] = np.log(df[price_col] / df[price_col].shift(1))
        features['volatility_20'] = TechnicalIndicators.realized_volatility(
            features['returns'], 20
        )
        
        # Momentum
        features['momentum_10'] = TechnicalIndicators.momentum(df[price_col], 10)
        
        # Price relative to moving averages
        features['price_to_sma20'] = df[price_col] / features['sma_20']
        features['price_to_sma50'] = df[price_col] / features['sma_50']
        
        # Volume features
        features['volume_sma_20'] = TechnicalIndicators.sma(df[volume_col], 20)
        features['volume_ratio'] = df[volume_col] / features['volume_sma_20']
        
        # Lag features (for sequence models)
        for lag in [1, 2, 3, 5, 10]:
            features[f'price_lag_{lag}'] = df[price_col].shift(lag)
            features[f'volume_lag_{lag}'] = df[volume_col].shift(lag)
        
        # Forward-fill any remaining NaNs from insufficient data
        # (First rows will still have NaNs due to rolling windows)
        features = features.fillna(method='ffill').fillna(0)
        
        return features


# Example usage and testing
if __name__ == "__main__":
    # Generate sample data
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=1000, freq='1min')
    
    # Simulate price data (random walk)
    price = 100 + np.cumsum(np.random.randn(1000) * 0.5)
    
    df = pd.DataFrame({
        'timestamp': dates,
        'open': price + np.random.randn(1000) * 0.1,
        'high': price + abs(np.random.randn(1000) * 0.3),
        'low': price - abs(np.random.randn(1000) * 0.3),
        'close': price,
        'volume': np.random.randint(1000, 10000, 1000)
    })
    
    # Compute all features
    indicators = TechnicalIndicators()
    features_df = indicators.compute_all_features(df)
    
    print(f"Original columns: {len(df.columns)}")
    print(f"Feature columns: {len(features_df.columns)}")
    print(f"\nSample features:")
    print(features_df[['close', 'rsi_14', 'macd', 'bb_width', 'atr_14']].tail())