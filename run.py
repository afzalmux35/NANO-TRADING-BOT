#!/usr/bin/env python3
"""
XAU/USD Auto Trading Bot - Entry Point
======================================
Production-ready gold scalping bot with MetaTrader 5 integration.

Usage:
    python run.py

Setup:
    1. Copy .env.example to .env
    2. Add your MT5 credentials to .env
    3. Ensure MT5 terminal is running
    4. Run this script
"""
from bot import TradingBot


def main():
    """Main entry point."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║           XAU/USD AUTO GOLD TRADING BOT                      ║
    ║                  Scalping Strategy                           ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    bot = TradingBot()
    bot.start()


if __name__ == "__main__":
    main()
