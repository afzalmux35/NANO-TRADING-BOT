"""
Configuration module for XAU/USD Trading Bot.
Loads and validates environment variables.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any

# Load environment variables from .env file
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)


class Config:
    """Configuration class for trading bot settings."""
    
    # MT5 Credentials
    MT5_LOGIN: int = int(os.getenv('MT5_LOGIN', 0))
    MT5_PASSWORD: str = os.getenv('MT5_PASSWORD', '')
    MT5_SERVER: str = os.getenv('MT5_SERVER', '')
    MT5_PATH: str = os.getenv('MT5_PATH', '')
    
    # Trading Parameters
    SYMBOL: str = os.getenv('SYMBOL', 'XAUUSD')
    RISK_PERCENT: float = float(os.getenv('RISK_PERCENT', 1.0))
    MAX_SPREAD_PIPS: float = float(os.getenv('MAX_SPREAD_PIPS', 0.5))
    CHECK_INTERVAL: int = int(os.getenv('CHECK_INTERVAL', 5))
    
    # Trading Hours
    TRADING_START_HOUR: int = int(os.getenv('TRADING_START_HOUR', 8))
    TRADING_END_HOUR: int = int(os.getenv('TRADING_END_HOUR', 22))
    
    # Risk Limits
    MAX_DAILY_LOSS_PERCENT: float = float(os.getenv('MAX_DAILY_LOSS_PERCENT', 5.0))
    MAX_CONCURRENT_TRADES: int = int(os.getenv('MAX_CONCURRENT_TRADES', 3))
    
    # Strategy Parameters
    RSI_PERIOD: int = int(os.getenv('RSI_PERIOD', 14))
    RSI_OVERSOLD: float = float(os.getenv('RSI_OVERSOLD', 35))
    RSI_OVERBOUGHT: float = float(os.getenv('RSI_OVERBOUGHT', 65))
    EMA_FAST: int = int(os.getenv('EMA_FAST', 9))
    EMA_SLOW: int = int(os.getenv('EMA_SLOW', 21))
    BB_PERIOD: int = int(os.getenv('BB_PERIOD', 20))
    BB_STD_DEV: float = float(os.getenv('BB_STD_DEV', 2.0))
    ATR_PERIOD: int = int(os.getenv('ATR_PERIOD', 14))
    
    # SL/TP Settings
    STOP_LOSS_PIPS: float = float(os.getenv('STOP_LOSS_PIPS', 50))
    TAKE_PROFIT_PIPS: float = float(os.getenv('TAKE_PROFIT_PIPS', 100))
    
    # Volatility Filter
    MIN_ATR_VALUE: float = float(os.getenv('MIN_ATR_VALUE', 0.5))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate all required configuration settings."""
        errors = []
        
        if cls.MT5_LOGIN == 0:
            errors.append("MT5_LOGIN is required")
        if not cls.MT5_PASSWORD:
            errors.append("MT5_PASSWORD is required")
        if not cls.MT5_SERVER:
            errors.append("MT5_SERVER is required")
        if not cls.MT5_PATH:
            errors.append("MT5_PATH is required")
        
        if cls.RISK_PERCENT <= 0 or cls.RISK_PERCENT > 10:
            errors.append("RISK_PERCENT must be between 0.1 and 10")
        
        if cls.MAX_SPREAD_PIPS <= 0:
            errors.append("MAX_SPREAD_PIPS must be greater than 0")
        
        if errors:
            print("❌ Configuration Errors:")
            for error in errors:
                print(f"   - {error}")
            return False
        
        return True
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Return configuration as dictionary."""
        return {
            'mt5_login': cls.MT5_LOGIN,
            'mt5_server': cls.MT5_SERVER,
            'symbol': cls.SYMBOL,
            'risk_percent': cls.RISK_PERCENT,
            'max_spread_pips': cls.MAX_SPREAD_PIPS,
            'check_interval': cls.CHECK_INTERVAL,
            'trading_start_hour': cls.TRADING_START_HOUR,
            'trading_end_hour': cls.TRADING_END_HOUR,
            'max_daily_loss_percent': cls.MAX_DAILY_LOSS_PERCENT,
            'max_concurrent_trades': cls.MAX_CONCURRENT_TRADES,
            'rsi_period': cls.RSI_PERIOD,
            'rsi_oversold': cls.RSI_OVERSOLD,
            'rsi_overbought': cls.RSI_OVERBOUGHT,
            'ema_fast': cls.EMA_FAST,
            'ema_slow': cls.EMA_SLOW,
            'bb_period': cls.BB_PERIOD,
            'bb_std_dev': cls.BB_STD_DEV,
            'atr_period': cls.ATR_PERIOD,
            'stop_loss_pips': cls.STOP_LOSS_PIPS,
            'take_profit_pips': cls.TAKE_PROFIT_PIPS,
            'min_atr_value': cls.MIN_ATR_VALUE,
        }
