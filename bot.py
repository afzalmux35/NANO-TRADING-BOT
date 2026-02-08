"""
Main Trading Bot - Orchestrates MT5 bridge, strategy, and risk management.
"""
import time
import signal
import sys
from datetime import datetime
from typing import Optional
import MetaTrader5 as mt5

from config import Config
from mt5_bridge import MT5Bridge
from risk_manager import RiskManager
from strategy.scalping_strategy import ScalpingStrategy
from utils.logger import logger, log_trade


class TradingBot:
    """
    Main trading bot class that coordinates all components.
    """
    
    def __init__(self):
        """Initialize the trading bot."""
        self.running = False
        self.mt5_bridge: Optional[MT5Bridge] = None
        self.risk_manager: Optional[RiskManager] = None
        self.strategy: Optional[ScalpingStrategy] = None
        
        # Statistics
        self.stats = {
            'signals_generated': 0,
            'trades_executed': 0,
            'trades_won': 0,
            'trades_lost': 0,
            'total_profit': 0.0,
        }
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info("🛑 Shutdown signal received...")
        self.stop()
        
    def initialize(self) -> bool:
        """
        Initialize all bot components.
        
        Returns:
            True if initialization successful
        """
        logger.info("=" * 60)
        logger.info("🚀 Initializing XAU/USD Trading Bot")
        logger.info("=" * 60)
        
        # Validate configuration
        if not Config.validate():
            return False
        
        config = Config.to_dict()
        
        # Initialize MT5 Bridge
        self.mt5_bridge = MT5Bridge(
            login=Config.MT5_LOGIN,
            password=Config.MT5_PASSWORD,
            server=Config.MT5_SERVER,
            path=Config.MT5_PATH
        )
        
        if not self.mt5_bridge.connect():
            logger.error("❌ Failed to connect to MT5")
            return False
        
        # Initialize Risk Manager
        self.risk_manager = RiskManager(config)
        
        # Initialize Strategy
        self.strategy = ScalpingStrategy(config)
        
        # Verify symbol is available
        symbol_info = self.mt5_bridge.get_symbol_info(Config.SYMBOL)
        if symbol_info is None:
            logger.error(f"❌ Symbol {Config.SYMBOL} not available")
            return False
        
        logger.info(f"📊 Symbol: {Config.SYMBOL}")
        logger.info(f"   Spread: {symbol_info['spread']} points")
        logger.info(f"   Digits: {symbol_info['digits']}")
        logger.info(f"   Min Volume: {symbol_info['volume_min']}")
        logger.info(f"   Max Volume: {symbol_info['volume_max']}")
        
        logger.info("✅ Bot initialized successfully")
        logger.info("=" * 60)
        
        return True
    
    def start(self):
        """Start the main trading loop."""
        if not self.initialize():
            logger.error("❌ Bot initialization failed")
            return
        
        self.running = True
        logger.info("▶️  Bot started - Monitoring for trading signals...")
        logger.info(f"   Check interval: {Config.CHECK_INTERVAL} seconds")
        logger.info("   Press Ctrl+C to stop\n")
        
        try:
            while self.running:
                self._trading_cycle()
                time.sleep(Config.CHECK_INTERVAL)
                
        except Exception as e:
            logger.error(f"❌ Trading loop error: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the bot gracefully."""
        if not self.running:
            return
            
        self.running = False
        logger.info("\n🛑 Stopping bot...")
        
        # Print statistics
        self._print_statistics()
        
        # Disconnect from MT5
        if self.mt5_bridge:
            self.mt5_bridge.disconnect()
        
        logger.info("👋 Bot stopped")
        sys.exit(0)
    
    def _trading_cycle(self):
        """Execute one trading cycle."""
        try:
            # Check connection
            if not self.mt5_bridge.is_connected():
                logger.warning("⚠️ MT5 disconnected, attempting reconnection...")
                if not self.mt5_bridge.connect():
                    return
            
            # Get account info
            account_info = self.mt5_bridge.get_account_info()
            if account_info is None:
                return
            
            # Get symbol info
            symbol_info = self.mt5_bridge.get_symbol_info(Config.SYMBOL)
            if symbol_info is None:
                return
            
            # Get current positions
            positions = self.mt5_bridge.get_positions()
            symbol_positions = [p for p in positions if p['symbol'] == Config.SYMBOL]
            
            # Update daily stats
            self.risk_manager.reset_daily_stats()
            
            # Get market data
            df = self.mt5_bridge.get_candles(
                Config.SYMBOL, 
                mt5.TIMEFRAME_M5, 
                count=100
            )
            
            if df is None or len(df) < 50:
                logger.warning("⚠️ Insufficient market data")
                return
            
            # Generate signal
            signal, signal_data = self.strategy.generate_signal(df)
            
            # Log indicator status
            current_hour = datetime.now().hour
            indicator_summary = self.strategy.get_indicator_summary(df)
            
            # Check if we should trade
            if signal:
                self.stats['signals_generated'] += 1
                logger.info(f"📊 Signal: {signal} ({signal_data.get('strength', 'N/A')})")
                logger.info(f"   {indicator_summary}")
                
                # Validate risk
                spread_pips = symbol_info['spread'] / (10 ** (symbol_info['digits'] - 1))
                lot_size = self.risk_manager.calculate_lot_size(
                    balance=account_info['balance'],
                    risk_percent=Config.RISK_PERCENT,
                    stop_loss_pips=Config.STOP_LOSS_PIPS,
                    pip_value=self.mt5_bridge.get_pip_value(Config.SYMBOL)
                )
                
                is_valid, reason = self.risk_manager.validate_trade(
                    symbol=Config.SYMBOL,
                    lot_size=lot_size,
                    current_spread=spread_pips,
                    current_hour=current_hour,
                    current_positions=len(symbol_positions),
                    balance=account_info['balance'],
                    account_info=account_info
                )
                
                if is_valid:
                    self._execute_trade(signal, symbol_info, lot_size, signal_data)
                else:
                    logger.warning(f"⚠️ Trade blocked: {reason}")
            else:
                # Log status periodically (every 12 cycles = ~1 minute)
                if int(time.time()) % 60 < Config.CHECK_INTERVAL:
                    logger.info(f"⏳ Monitoring... | {indicator_summary}")
                    if 'reason' in signal_data:
                        logger.debug(f"   No signal: {signal_data['reason']}")
            
            # Monitor existing positions
            self._monitor_positions(symbol_positions)
            
        except Exception as e:
            logger.error(f"❌ Trading cycle error: {e}")
    
    def _execute_trade(self, signal: str, symbol_info: dict, 
                       lot_size: float, signal_data: dict):
        """
        Execute a trade based on signal.
        
        Args:
            signal: 'BUY' or 'SELL'
            symbol_info: Symbol information dictionary
            lot_size: Calculated lot size
            signal_data: Signal data dictionary
        """
        try:
            # Calculate SL and TP
            entry_price = symbol_info['ask'] if signal == 'BUY' else symbol_info['bid']
            sl, tp = self.strategy.calculate_sl_tp(
                entry_price, signal, signal_data.get('atr')
            )
            
            logger.info(f"💵 Executing {signal} | Volume: {lot_size} | "
                       f"Entry: {entry_price} | SL: {sl} | TP: {tp}")
            
            # Place order
            success, result = self.mt5_bridge.place_order(
                symbol=Config.SYMBOL,
                order_type=signal,
                volume=lot_size,
                sl=sl,
                tp=tp,
                comment="XAU Scalp"
            )
            
            if success:
                self.stats['trades_executed'] += 1
                log_trade(
                    symbol=Config.SYMBOL,
                    action=signal,
                    volume=lot_size,
                    price=entry_price,
                    sl=sl,
                    tp=tp,
                    ticket=result.get('ticket', 0)
                )
                logger.info(f"✅ Trade executed successfully | Ticket: {result['ticket']}")
            else:
                logger.error(f"❌ Trade failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"❌ Error executing trade: {e}")
    
    def _monitor_positions(self, positions: list):
        """
        Monitor and update statistics for open positions.
        
        Args:
            positions: List of open position dictionaries
        """
        if not positions:
            return
        
        total_profit = sum(p['profit'] + p['swap'] for p in positions)
        
        # Log position status every minute
        if int(time.time()) % 60 < Config.CHECK_INTERVAL:
            logger.info(f"📈 Open positions: {len(positions)} | Unrealized P&L: ${total_profit:.2f}")
            
            for pos in positions:
                logger.info(f"   {pos['type']} {pos['volume']} @ {pos['open_price']} | "
                           f"Current: {pos['current_price']} | P&L: ${pos['profit']:.2f}")
    
    def _print_statistics(self):
        """Print final trading statistics."""
        logger.info("=" * 60)
        logger.info("📊 TRADING STATISTICS")
        logger.info("=" * 60)
        logger.info(f"Signals Generated: {self.stats['signals_generated']}")
        logger.info(f"Trades Executed: {self.stats['trades_executed']}")
        logger.info(f"Win Rate: {self.stats['trades_won']}/{self.stats['trades_executed']} "
                   f"({self.stats['trades_won']/max(1,self.stats['trades_executed'])*100:.1f}%)")
        logger.info(f"Total P&L: ${self.stats['total_profit']:.2f}")
        
        # Risk summary
        risk_summary = self.risk_manager.get_risk_summary()
        logger.info(f"Daily Trades: {risk_summary['daily_trades']}")
        logger.info(f"Daily P&L: ${risk_summary['daily_loss']:.2f}")
        logger.info("=" * 60)


def main():
    """Main entry point."""
    bot = TradingBot()
    bot.start()


if __name__ == "__main__":
    main()
