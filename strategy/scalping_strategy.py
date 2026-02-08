"""
Scalping Strategy Module - Multi-indicator scalping strategy for XAU/USD.
Uses RSI, EMA, Bollinger Bands, and ATR for signal generation.
"""
from typing import Optional, Dict, Tuple
import pandas as pd
import numpy as np

from utils.logger import logger


class ScalpingStrategy:
    """
    Advanced scalping strategy for XAU/USD.
    
    Signal Logic:
    - BUY: RSI < oversold + Price touches lower BB + EMA fast > EMA slow (uptrend)
    - SELL: RSI > overbought + Price touches upper BB + EMA fast < EMA slow (downtrend)
    """
    
    def __init__(self, config: Dict):
        """
        Initialize scalping strategy.
        
        Args:
            config: Strategy configuration dictionary
        """
        self.config = config
        
        # Indicator parameters
        self.rsi_period = config.get('rsi_period', 14)
        self.rsi_oversold = config.get('rsi_oversold', 35)
        self.rsi_overbought = config.get('rsi_overbought', 65)
        self.ema_fast = config.get('ema_fast', 9)
        self.ema_slow = config.get('ema_slow', 21)
        self.bb_period = config.get('bb_period', 20)
        self.bb_std_dev = config.get('bb_std_dev', 2.0)
        self.atr_period = config.get('atr_period', 14)
        
        # SL/TP settings
        self.stop_loss_pips = config.get('stop_loss_pips', 50)
        self.take_profit_pips = config.get('take_profit_pips', 100)
        self.min_atr = config.get('min_atr_value', 0.5)
    
    def calculate_rsi(self, data: pd.Series, period: int = 14) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI).
        
        Args:
            data: Price series (typically close prices)
            period: RSI period
            
        Returns:
            RSI values series
        """
        delta = data.diff()
        
        # Separate gains and losses
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        # Calculate RS and RSI
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def calculate_ema(self, data: pd.Series, period: int) -> pd.Series:
        """
        Calculate Exponential Moving Average (EMA).
        
        Args:
            data: Price series
            period: EMA period
            
        Returns:
            EMA values series
        """
        return data.ewm(span=period, adjust=False).mean()
    
    def calculate_bollinger_bands(self, data: pd.Series, period: int = 20, 
                                   std_dev: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate Bollinger Bands.
        
        Args:
            data: Price series
            period: Moving average period
            std_dev: Standard deviation multiplier
            
        Returns:
            Tuple of (upper_band, middle_band, lower_band)
        """
        middle_band = data.rolling(window=period).mean()
        std = data.rolling(window=period).std()
        
        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)
        
        return upper_band, middle_band, lower_band
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        Calculate Average True Range (ATR).
        
        Args:
            df: DataFrame with OHLC data
            period: ATR period
            
        Returns:
            ATR values series
        """
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        
        atr = true_range.rolling(window=period).mean()
        
        return atr
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all technical indicators.
        
        Args:
            df: DataFrame with OHLC data
            
        Returns:
            DataFrame with added indicator columns
        """
        # Make a copy to avoid modifying original
        df = df.copy()
        
        # RSI
        df['rsi'] = self.calculate_rsi(df['close'], self.rsi_period)
        
        # EMAs
        df['ema_fast'] = self.calculate_ema(df['close'], self.ema_fast)
        df['ema_slow'] = self.calculate_ema(df['close'], self.ema_slow)
        
        # Bollinger Bands
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = \
            self.calculate_bollinger_bands(df['close'], self.bb_period, self.bb_std_dev)
        
        # ATR
        df['atr'] = self.calculate_atr(df, self.atr_period)
        
        return df
    
    def generate_signal(self, df: pd.DataFrame) -> Tuple[Optional[str], Dict]:
        """
        Generate trading signal based on indicator analysis.
        
        Args:
            df: DataFrame with OHLC data
            
        Returns:
            Tuple of (signal: str or None, signal_data: dict)
        """
        try:
            # Calculate indicators
            df = self.calculate_indicators(df)
            
            # Get latest values
            latest = df.iloc[-1]
            
            signal_data = {
                'rsi': round(latest['rsi'], 2),
                'ema_fast': round(latest['ema_fast'], 2),
                'ema_slow': round(latest['ema_slow'], 2),
                'bb_upper': round(latest['bb_upper'], 2),
                'bb_lower': round(latest['bb_lower'], 2),
                'atr': round(latest['atr'], 2),
                'close': round(latest['close'], 2),
            }
            
            # Check if we have enough data
            if df['rsi'].isna().iloc[-1]:
                return None, signal_data
            
            # Volatility filter
            if latest['atr'] < self.min_atr:
                signal_data['reason'] = 'Insufficient volatility'
                return None, signal_data
            
            # Trend determination
            uptrend = latest['ema_fast'] > latest['ema_slow']
            downtrend = latest['ema_fast'] < latest['ema_slow']
            
            # BUY Signal Logic
            buy_conditions = [
                latest['rsi'] < self.rsi_oversold,  # Oversold
                latest['close'] <= latest['bb_lower'],  # Price at/below lower band
                uptrend,  # Uptrend confirmation
            ]
            
            if all(buy_conditions):
                signal_data['signal'] = 'BUY'
                signal_data['strength'] = self._calculate_signal_strength(
                    latest['rsi'], self.rsi_oversold, 'buy'
                )
                return 'BUY', signal_data
            
            # SELL Signal Logic
            sell_conditions = [
                latest['rsi'] > self.rsi_overbought,  # Overbought
                latest['close'] >= latest['bb_upper'],  # Price at/above upper band
                downtrend,  # Downtrend confirmation
            ]
            
            if all(sell_conditions):
                signal_data['signal'] = 'SELL'
                signal_data['strength'] = self._calculate_signal_strength(
                    latest['rsi'], self.rsi_overbought, 'sell'
                )
                return 'SELL', signal_data
            
            # No signal
            signal_data['reason'] = self._get_no_signal_reason(
                latest, uptrend, downtrend
            )
            return None, signal_data
            
        except Exception as e:
            logger.error(f"❌ Error generating signal: {e}")
            return None, {'error': str(e)}
    
    def _calculate_signal_strength(self, rsi: float, threshold: float, 
                                    direction: str) -> str:
        """
        Calculate signal strength based on RSI deviation from threshold.
        
        Args:
            rsi: Current RSI value
            threshold: RSI threshold (oversold/overbought)
            direction: 'buy' or 'sell'
            
        Returns:
            Strength string: 'STRONG', 'MODERATE', or 'WEAK'
        """
        if direction == 'buy':
            deviation = threshold - rsi
        else:
            deviation = rsi - threshold
        
        if deviation >= 15:
            return 'STRONG'
        elif deviation >= 10:
            return 'MODERATE'
        else:
            return 'WEAK'
    
    def _get_no_signal_reason(self, latest: pd.Series, 
                               uptrend: bool, downtrend: bool) -> str:
        """Get reason why no signal was generated."""
        reasons = []
        
        if self.rsi_oversold <= latest['rsi'] <= self.rsi_overbought:
            reasons.append(f"RSI neutral ({latest['rsi']:.1f})")
        
        if latest['bb_lower'] < latest['close'] < latest['bb_upper']:
            reasons.append("Price within BB bands")
        
        if not uptrend and not downtrend:
            reasons.append("No clear trend")
        
        return ', '.join(reasons) if reasons else 'Waiting for setup'
    
    def calculate_sl_tp(self, entry_price: float, signal: str, 
                        atr: float = None) -> Tuple[float, float]:
        """
        Calculate stop loss and take profit levels.
        
        Args:
            entry_price: Entry price
            signal: 'BUY' or 'SELL'
            atr: Current ATR value (optional)
            
        Returns:
            Tuple of (stop_loss, take_profit)
        """
        # Use ATR-based SL if available, otherwise use fixed pips
        if atr and atr > 0:
            sl_distance = max(atr * 2, self.stop_loss_pips / 100)
            tp_distance = max(atr * 4, self.take_profit_pips / 100)
        else:
            # For XAU/USD: convert pips to price (1 pip = 0.01)
            sl_distance = self.stop_loss_pips / 100
            tp_distance = self.take_profit_pips / 100
        
        if signal == 'BUY':
            sl = entry_price - sl_distance
            tp = entry_price + tp_distance
        else:  # SELL
            sl = entry_price + sl_distance
            tp = entry_price - tp_distance
        
        return round(sl, 2), round(tp, 2)
    
    def get_indicator_summary(self, df: pd.DataFrame) -> str:
        """
        Get a formatted summary of current indicator values.
        
        Args:
            df: DataFrame with indicator data
            
        Returns:
            Formatted summary string
        """
        try:
            df = self.calculate_indicators(df)
            latest = df.iloc[-1]
            
            summary = (
                f"RSI: {latest['rsi']:.1f} | "
                f"EMA{self.ema_fast}: {latest['ema_fast']:.2f} | "
                f"EMA{self.ema_slow}: {latest['ema_slow']:.2f} | "
                f"ATR: {latest['atr']:.2f}"
            )
            
            return summary
            
        except Exception as e:
            return f"Error: {e}"
