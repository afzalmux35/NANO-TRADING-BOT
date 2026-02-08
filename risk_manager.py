"""
Risk Management Module - Handles position sizing, risk limits, and trading rules.
"""
from datetime import datetime
from typing import Optional, Dict
import MetaTrader5 as mt5

from utils.logger import logger


class RiskManager:
    """Manages trading risk and position sizing."""
    
    def __init__(self, config: Dict):
        """
        Initialize Risk Manager.
        
        Args:
            config: Configuration dictionary with risk parameters
        """
        self.config = config
        self.daily_loss = 0.0
        self.daily_trades = 0
        self.last_reset = datetime.now().date()
        self.max_daily_loss_reached = False
        
    def reset_daily_stats(self):
        """Reset daily statistics (call at new day)."""
        current_date = datetime.now().date()
        if current_date != self.last_reset:
            self.daily_loss = 0.0
            self.daily_trades = 0
            self.max_daily_loss_reached = False
            self.last_reset = current_date
            logger.info("📅 Daily statistics reset")
    
    def calculate_lot_size(self, balance: float, risk_percent: float, 
                          stop_loss_pips: float, pip_value: float) -> float:
        """
        Calculate position size based on account balance and risk.
        
        Formula: lot = (balance * risk_percent) / (stop_loss_pips * pip_value)
        
        Args:
            balance: Account balance
            risk_percent: Risk percentage (e.g., 1.0 for 1%)
            stop_loss_pips: Stop loss in pips
            pip_value: Value of 1 pip in account currency
            
        Returns:
            Calculated lot size
        """
        try:
            # Calculate risk amount
            risk_amount = balance * (risk_percent / 100)
            
            # Calculate lot size
            if stop_loss_pips > 0 and pip_value > 0:
                lot_size = risk_amount / (stop_loss_pips * pip_value)
            else:
                # Fallback to minimum lot
                lot_size = 0.01
            
            # Round to 2 decimal places
            lot_size = round(lot_size, 2)
            
            # Apply limits
            min_lot = 0.01
            max_lot = 10.0
            
            lot_size = max(min_lot, min(lot_size, max_lot))
            
            return lot_size
            
        except Exception as e:
            logger.error(f"❌ Error calculating lot size: {e}")
            return 0.01  # Return minimum lot as fallback
    
    def check_trading_hours(self, current_hour: int) -> bool:
        """
        Check if current hour is within allowed trading hours.
        
        Args:
            current_hour: Current hour (0-23)
            
        Returns:
            True if trading is allowed
        """
        start_hour = self.config.get('trading_start_hour', 8)
        end_hour = self.config.get('trading_end_hour', 22)
        
        if start_hour <= end_hour:
            return start_hour <= current_hour < end_hour
        else:
            # Handle overnight sessions (e.g., 22:00 - 06:00)
            return current_hour >= start_hour or current_hour < end_hour
    
    def check_spread(self, current_spread: float) -> bool:
        """
        Check if current spread is within acceptable limits.
        
        Args:
            current_spread: Current spread in pips
            
        Returns:
            True if spread is acceptable
        """
        max_spread = self.config.get('max_spread_pips', 0.5)
        
        if current_spread > max_spread:
            return False
        return True
    
    def check_daily_loss_limit(self, balance: float) -> bool:
        """
        Check if daily loss limit has been reached.
        
        Args:
            balance: Current account balance
            
        Returns:
            True if trading is still allowed
        """
        self.reset_daily_stats()
        
        if self.max_daily_loss_reached:
            return False
        
        max_loss_percent = self.config.get('max_daily_loss_percent', 5.0)
        max_loss_amount = balance * (max_loss_percent / 100)
        
        if abs(self.daily_loss) >= max_loss_amount:
            self.max_daily_loss_reached = True
            logger.warning(f"🚫 Daily loss limit reached: ${abs(self.daily_loss):.2f}")
            return False
        
        return True
    
    def check_concurrent_trades(self, current_positions: int) -> bool:
        """
        Check if maximum concurrent trades limit is reached.
        
        Args:
            current_positions: Number of current open positions
            
        Returns:
            True if new trades are allowed
        """
        max_trades = self.config.get('max_concurrent_trades', 3)
        return current_positions < max_trades
    
    def check_margin_requirement(self, symbol: str, lot_size: float, 
                                  account_info: Dict) -> bool:
        """
        Check if account has sufficient margin for trade.
        
        Args:
            symbol: Trading symbol
            lot_size: Proposed lot size
            account_info: Account information dictionary
            
        Returns:
            True if sufficient margin available
        """
        try:
            free_margin = account_info.get('free_margin', 0)
            
            # Estimate margin requirement (conservative)
            # For XAU/USD: margin ≈ price * lot_size / leverage
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                return False
            
            leverage = account_info.get('leverage', 100)
            price = symbol_info.ask
            
            # Calculate required margin
            if symbol == 'XAUUSD':
                required_margin = (price * lot_size * 100) / leverage
            else:
                required_margin = (price * lot_size) / leverage
            
            # Require 2x margin as buffer
            required_margin *= 2
            
            if free_margin < required_margin:
                logger.warning(f"⚠️ Insufficient margin: Free=${free_margin:.2f}, "
                             f"Required=${required_margin:.2f}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error checking margin: {e}")
            return False
    
    def validate_trade(self, symbol: str, lot_size: float, 
                       current_spread: float, current_hour: int,
                       current_positions: int, balance: float,
                       account_info: Dict) -> tuple[bool, str]:
        """
        Perform comprehensive trade validation.
        
        Args:
            symbol: Trading symbol
            lot_size: Proposed lot size
            current_spread: Current spread
            current_hour: Current hour
            current_positions: Number of open positions
            balance: Account balance
            account_info: Account information
            
        Returns:
            Tuple of (is_valid: bool, reason: str)
        """
        # Check trading hours
        if not self.check_trading_hours(current_hour):
            return False, "Outside trading hours"
        
        # Check spread
        if not self.check_spread(current_spread):
            return False, f"Spread too high: {current_spread} pips"
        
        # Check daily loss limit
        if not self.check_daily_loss_limit(balance):
            return False, "Daily loss limit reached"
        
        # Check concurrent trades
        if not self.check_concurrent_trades(current_positions):
            return False, f"Max concurrent trades reached: {current_positions}"
        
        # Check margin
        if not self.check_margin_requirement(symbol, lot_size, account_info):
            return False, "Insufficient margin"
        
        return True, "Trade validated"
    
    def update_daily_stats(self, profit: float):
        """
        Update daily statistics with trade result.
        
        Args:
            profit: Trade profit/loss
        """
        self.reset_daily_stats()
        
        self.daily_trades += 1
        
        if profit < 0:
            self.daily_loss += profit  # profit is negative for loss
            
        logger.info(f"📊 Daily Stats - Trades: {self.daily_trades}, "
                   f"P&L: ${self.daily_loss:.2f}")
    
    def get_risk_summary(self) -> Dict:
        """Get current risk status summary."""
        self.reset_daily_stats()
        
        return {
            'daily_trades': self.daily_trades,
            'daily_loss': self.daily_loss,
            'max_loss_reached': self.max_daily_loss_reached,
        }
