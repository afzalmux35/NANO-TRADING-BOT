"""
MT5 Bridge Module - Handles all MetaTrader 5 interactions.
Provides connection management, account info, market data, and order execution.
"""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import MetaTrader5 as mt5

from utils.logger import logger


class MT5Bridge:
    """Bridge class for MetaTrader 5 integration."""
    
    def __init__(self, login: int, password: str, server: str, path: str):
        """
        Initialize MT5 Bridge.
        
        Args:
            login: MT5 account login
            password: MT5 account password
            server: MT5 broker server
            path: Path to MT5 terminal executable
        """
        self.login = login
        self.password = password
        self.server = server
        self.path = path
        self.connected = False
        self.symbol_info_cache = {}
        
    def connect(self) -> bool:
        """
        Connect to MT5 terminal.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            logger.info("🔗 Connecting to MT5 terminal...")
            
            # Initialize MT5
            if not mt5.initialize(path=self.path):
                logger.error(f"❌ MT5 initialization failed: {mt5.last_error()}")
                return False
            
            # Login to account
            authorized = mt5.login(
                login=self.login,
                password=self.password,
                server=self.server
            )
            
            if not authorized:
                logger.error(f"❌ MT5 login failed: {mt5.last_error()}")
                mt5.shutdown()
                return False
            
            self.connected = True
            account_info = mt5.account_info()
            
            logger.info(f"✅ Connected to MT5")
            logger.info(f"   Account: {account_info.login}")
            logger.info(f"   Server: {account_info.server}")
            logger.info(f"   Balance: ${account_info.balance:,.2f}")
            logger.info(f"   Equity: ${account_info.equity:,.2f}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ MT5 connection error: {e}")
            return False
    
    def disconnect(self) -> None:
        """Disconnect from MT5 terminal."""
        if self.connected:
            mt5.shutdown()
            self.connected = False
            logger.info("👋 Disconnected from MT5")
    
    def is_connected(self) -> bool:
        """Check if MT5 connection is active."""
        if not self.connected:
            return False
        
        try:
            # Ping the terminal
            terminal_info = mt5.terminal_info()
            return terminal_info is not None and terminal_info.connected
        except:
            return False
    
    def get_account_info(self) -> Optional[Dict]:
        """
        Get current account information.
        
        Returns:
            Dictionary with account info or None if error
        """
        try:
            account = mt5.account_info()
            if account is None:
                return None
            
            return {
                'login': account.login,
                'server': account.server,
                'balance': account.balance,
                'equity': account.equity,
                'margin': account.margin,
                'free_margin': account.margin_free,
                'margin_level': account.margin_level,
                'currency': account.currency,
                'leverage': account.leverage,
            }
        except Exception as e:
            logger.error(f"❌ Error getting account info: {e}")
            return None
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """
        Get symbol information.
        
        Args:
            symbol: Trading symbol (e.g., 'XAUUSD')
            
        Returns:
            Dictionary with symbol info or None
        """
        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                return None
            
            return {
                'name': symbol_info.name,
                'bid': symbol_info.bid,
                'ask': symbol_info.ask,
                'spread': symbol_info.spread,
                'point': symbol_info.point,
                'digits': symbol_info.digits,
                'trade_allowed': symbol_info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL,
                'volume_min': symbol_info.volume_min,
                'volume_max': symbol_info.volume_max,
                'volume_step': symbol_info.volume_step,
                'tick_size': symbol_info.trade_tick_size,
                'tick_value': symbol_info.trade_tick_value,
            }
        except Exception as e:
            logger.error(f"❌ Error getting symbol info: {e}")
            return None
    
    def get_candles(self, symbol: str, timeframe: int = mt5.TIMEFRAME_M5, 
                    count: int = 100) -> Optional[pd.DataFrame]:
        """
        Get historical candle data.
        
        Args:
            symbol: Trading symbol
            timeframe: MT5 timeframe constant
            count: Number of candles to retrieve
            
        Returns:
            DataFrame with OHLCV data or None
        """
        try:
            rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
            if rates is None or len(rates) == 0:
                logger.warning(f"⚠️ No data received for {symbol}")
                return None
            
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            df.set_index('time', inplace=True)
            
            return df
        except Exception as e:
            logger.error(f"❌ Error getting candles: {e}")
            return None
    
    def get_positions(self) -> List[Dict]:
        """
        Get all open positions.
        
        Returns:
            List of open position dictionaries
        """
        try:
            positions = mt5.positions_get()
            if positions is None:
                return []
            
            result = []
            for pos in positions:
                result.append({
                    'ticket': pos.ticket,
                    'symbol': pos.symbol,
                    'type': 'BUY' if pos.type == mt5.ORDER_TYPE_BUY else 'SELL',
                    'volume': pos.volume,
                    'open_price': pos.price_open,
                    'current_price': pos.price_current,
                    'sl': pos.sl,
                    'tp': pos.tp,
                    'profit': pos.profit,
                    'swap': pos.swap,
                    'comment': pos.comment,
                    'open_time': datetime.fromtimestamp(pos.time),
                })
            return result
        except Exception as e:
            logger.error(f"❌ Error getting positions: {e}")
            return []
    
    def get_orders(self) -> List[Dict]:
        """
        Get all pending orders.
        
        Returns:
            List of pending order dictionaries
        """
        try:
            orders = mt5.orders_get()
            if orders is None:
                return []
            
            result = []
            for order in orders:
                result.append({
                    'ticket': order.ticket,
                    'symbol': order.symbol,
                    'type': order.type,
                    'volume': order.volume_current,
                    'price': order.price_open,
                    'sl': order.sl,
                    'tp': order.tp,
                })
            return result
        except Exception as e:
            logger.error(f"❌ Error getting orders: {e}")
            return []
    
    def place_order(self, symbol: str, order_type: str, volume: float,
                   sl: float = 0, tp: float = 0, comment: str = "") -> Tuple[bool, Dict]:
        """
        Place a market order.
        
        Args:
            symbol: Trading symbol
            order_type: 'BUY' or 'SELL'
            volume: Order volume in lots
            sl: Stop loss price (0 for no SL)
            tp: Take profit price (0 for no TP)
            comment: Order comment
            
        Returns:
            Tuple of (success: bool, result: dict)
        """
        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                return False, {"error": "Symbol not found"}
            
            # Ensure symbol is visible in MarketWatch
            if not symbol_info.visible:
                logger.warning(f"⚠️ {symbol} not visible, selecting...")
                if not mt5.symbol_select(symbol, True):
                    return False, {"error": "Failed to select symbol"}
            
            # Determine order type and price
            if order_type.upper() == 'BUY':
                order_type_mt5 = mt5.ORDER_TYPE_BUY
                price = symbol_info.ask
            elif order_type.upper() == 'SELL':
                order_type_mt5 = mt5.ORDER_TYPE_SELL
                price = symbol_info.bid
            else:
                return False, {"error": f"Invalid order type: {order_type}"}
            
            # Prepare order request
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": float(volume),
                "type": order_type_mt5,
                "price": price,
                "deviation": 10,  # Slippage in points
                "magic": 234000,  # EA magic number
                "comment": comment or "XAU Bot",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            # Add SL and TP if provided
            if sl > 0:
                request["sl"] = float(sl)
            if tp > 0:
                request["tp"] = float(tp)
            
            # Send order
            result = mt5.order_send(request)
            
            if result is None:
                return False, {"error": "Order send returned None"}
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                error_msg = f"Order failed: {result.retcode} - {result.comment}"
                logger.error(f"❌ {error_msg}")
                return False, {"error": error_msg, "retcode": result.retcode}
            
            logger.info(f"💰 Order executed: {order_type} {volume} {symbol} @ {price}")
            logger.info(f"   Ticket: {result.order}")
            
            return True, {
                "ticket": result.order,
                "volume": result.volume,
                "price": result.price,
                "bid": result.bid,
                "ask": result.ask,
                "comment": result.comment,
            }
            
        except Exception as e:
            logger.error(f"❌ Error placing order: {e}")
            return False, {"error": str(e)}
    
    def close_position(self, ticket: int) -> Tuple[bool, Dict]:
        """
        Close an open position by ticket.
        
        Args:
            ticket: Position ticket number
            
        Returns:
            Tuple of (success: bool, result: dict)
        """
        try:
            position = mt5.positions_get(ticket=ticket)
            if position is None or len(position) == 0:
                return False, {"error": "Position not found"}
            
            pos = position[0]
            symbol = pos.symbol
            symbol_info = mt5.symbol_info(symbol)
            
            # Determine closing price and order type
            if pos.type == mt5.ORDER_TYPE_BUY:
                order_type = mt5.ORDER_TYPE_SELL
                price = symbol_info.bid
            else:
                order_type = mt5.ORDER_TYPE_BUY
                price = symbol_info.ask
            
            # Prepare close request
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": pos.volume,
                "type": order_type,
                "position": ticket,
                "price": price,
                "deviation": 10,
                "magic": 234000,
                "comment": "Close position",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            result = mt5.order_send(request)
            
            if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
                error_msg = f"Close failed: {result.retcode if result else 'None'}"
                return False, {"error": error_msg}
            
            logger.info(f"📋 Position closed: Ticket {ticket}")
            return True, {"ticket": result.order, "price": result.price}
            
        except Exception as e:
            logger.error(f"❌ Error closing position: {e}")
            return False, {"error": str(e)}
    
    def get_pip_value(self, symbol: str) -> float:
        """
        Get the pip value for a symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Pip value in account currency
        """
        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                return 0.0
            
            # For XAU/USD, 1 pip = 0.01 (2 decimal places)
            if symbol == 'XAUUSD':
                return symbol_info.trade_tick_value * 100
            
            # For forex pairs
            if symbol_info.digits == 5:
                return symbol_info.trade_tick_value * 10
            else:
                return symbol_info.trade_tick_value
                
        except Exception as e:
            logger.error(f"❌ Error getting pip value: {e}")
            return 0.0
