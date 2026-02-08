"""
Logging configuration for the trading bot.
Provides file and console logging with color support.
"""
import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path
from colorama import init, Fore, Style

# Initialize colorama
init(autoreset=True)

# Create logs directory
LOGS_DIR = Path(__file__).parent.parent / 'logs'
LOGS_DIR.mkdir(exist_ok=True)


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for console output."""
    
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.GREEN,
        'WARNING': Fore.YELLOW,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.MAGENTA + Style.BRIGHT,
    }
    
    def format(self, record):
        # Add color to levelname for console
        log_color = self.COLORS.get(record.levelname, '')
        record.levelname = f"{log_color}{record.levelname}{Style.RESET_ALL}"
        return super().format(record)


class EmojiFilter(logging.Filter):
    """Add emoji indicators to log messages."""
    
    EMOJIS = {
        'DEBUG': '🔍',
        'INFO': 'ℹ️',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '🚨',
        'TRADE': '💰',
        'SIGNAL': '📊',
        'CONNECT': '🔗',
        'PROFIT': '💵',
        'LOSS': '📉',
    }
    
    def filter(self, record):
        # Check if message has a custom emoji tag
        for tag, emoji in self.EMOJIS.items():
            if hasattr(record, 'emoji') and record.emoji == tag:
                record.msg = f"{emoji} {record.msg}"
                break
        return True


def setup_logger(name: str = 'trading_bot') -> logging.Logger:
    """
    Setup and configure logger with file and console handlers.
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # Prevent duplicate handlers
    if logger.handlers:
        return logger
    
    # Create formatters
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_formatter = ColoredFormatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # File handler with rotation
    log_file = LOGS_DIR / f'trading_{datetime.now().strftime("%Y%m%d")}.log'
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    
    # Error file handler
    error_file = LOGS_DIR / f'errors_{datetime.now().strftime("%Y%m%d")}.log'
    error_handler = logging.FileHandler(error_file)
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(file_formatter)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(error_handler)
    logger.addHandler(console_handler)
    
    # Add emoji filter
    emoji_filter = EmojiFilter()
    logger.addFilter(emoji_filter)
    
    return logger


def get_trade_logger() -> logging.Logger:
    """Get logger specifically for trade events."""
    logger = logging.getLogger('trade_logger')
    
    if logger.handlers:
        return logger
    
    logger.setLevel(logging.INFO)
    
    # Trade log file
    trade_file = LOGS_DIR / f'trades_{datetime.now().strftime("%Y%m%d")}.csv'
    trade_handler = logging.FileHandler(trade_file)
    trade_handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s,%(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    trade_handler.setFormatter(formatter)
    logger.addHandler(trade_handler)
    
    return logger


def log_trade(symbol: str, action: str, volume: float, price: float, 
              sl: float, tp: float, ticket: int = 0):
    """Log a trade to CSV file."""
    logger = get_trade_logger()
    logger.info(f"{symbol},{action},{volume},{price},{sl},{tp},{ticket}")


# Create global logger instance
logger = setup_logger()
