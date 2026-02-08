# 🥇 XAU/USD Auto Gold Trading Bot

A production-ready, automated scalping bot for XAU/USD (Gold) with MetaTrader 5 integration. Features a powerful multi-indicator strategy with comprehensive risk management.

---

## ⚡ Features

- **🔌 MT5 Bridge** - Seamless integration with MetaTrader 5 terminal
- **📊 Powerful Scalping Strategy** - RSI + EMA + Bollinger Bands + ATR
- **🛡️ Smart Risk Management** - Auto position sizing, daily loss limits, spread filters
- **⏰ Trading Hours Control** - Trade only during liquid market hours
- **📈 Real-time Monitoring** - Live P&L tracking and statistics
- **📝 Comprehensive Logging** - File and console logging with trade history

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.8+
- MetaTrader 5 terminal installed
- MT5 account with XAU/USD (Gold) trading enabled
- Windows (MT5 Python API requires Windows)

### 2. Installation

```bash
# Clone or extract the bot
cd auto-gold-bot

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
notepad .env
```

**Required settings in `.env`:**

```ini
MT5_LOGIN=12345678
MT5_PASSWORD=your_password
MT5_SERVER=YourBroker-Server
MT5_PATH=C:/Program Files/MetaTrader 5/terminal64.exe
```

### 4. Start MT5 Terminal

1. Open MetaTrader 5
2. Login to your account
3. Enable **"AutoTrading"** button (green)
4. Keep the terminal running

### 5. Run the Bot

```bash
python run.py
```

---

## ⚙️ Configuration Options

### Account Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `MT5_LOGIN` | Your MT5 account number | Required |
| `MT5_PASSWORD` | Your MT5 password | Required |
| `MT5_SERVER` | Your broker's server name | Required |
| `MT5_PATH` | Path to terminal64.exe | Required |

### Trading Parameters

| Variable | Description | Default |
|----------|-------------|---------|
| `SYMBOL` | Trading symbol | XAUUSD |
| `RISK_PERCENT` | Risk per trade (% of balance) | 1.0 |
| `MAX_SPREAD_PIPS` | Max acceptable spread in pips | 0.5 |
| `CHECK_INTERVAL` | Seconds between checks | 5 |

### Risk Limits

| Variable | Description | Default |
|----------|-------------|---------|
| `MAX_DAILY_LOSS_PERCENT` | Stop trading after this % loss | 5.0 |
| `MAX_CONCURRENT_TRADES` | Max open positions | 3 |

### Strategy Parameters

| Variable | Description | Default |
|----------|-------------|---------|
| `RSI_PERIOD` | RSI calculation period | 14 |
| `RSI_OVERSOLD` | RSI oversold threshold | 35 |
| `RSI_OVERBOUGHT` | RSI overbought threshold | 65 |
| `EMA_FAST` | Fast EMA period | 9 |
| `EMA_SLOW` | Slow EMA period | 21 |
| `BB_PERIOD` | Bollinger Bands period | 20 |
| `BB_STD_DEV` | BB standard deviation | 2.0 |
| `STOP_LOSS_PIPS` | Stop loss in pips | 50 |
| `TAKE_PROFIT_PIPS` | Take profit in pips | 100 |

---

## 📊 Trading Strategy

### Signal Logic

**BUY Signal:**
- RSI < 35 (oversold condition)
- Price touches or breaks below lower Bollinger Band
- EMA 9 > EMA 21 (uptrend confirmation)

**SELL Signal:**
- RSI > 65 (overbought condition)
- Price touches or breaks above upper Bollinger Band
- EMA 9 < EMA 21 (downtrend confirmation)

### Risk Management

1. **Position Sizing** - Lot size auto-calculated based on:
   - Account balance
   - Risk percentage
   - Stop loss distance

2. **Spread Filter** - Won't trade if spread exceeds `MAX_SPREAD_PIPS`

3. **Time Filter** - Only trades during configured hours (default: 08:00-22:00)

4. **Daily Loss Limit** - Stops trading if daily loss reaches limit

5. **Margin Check** - Verifies sufficient free margin before trading

---

## 📁 Project Structure

```
auto-gold-bot/
 .env                  # Your configuration (create from .env.example)
 .env.example          # Configuration template
 requirements.txt      # Python dependencies
 run.py               # Entry point
 config.py            # Configuration loader
 bot.py               # Main bot orchestrator
 mt5_bridge.py        # MT5 terminal integration
 risk_manager.py      # Risk management logic
 strategy/
   ├── __init__.py
   └── scalping_strategy.py  # Trading strategy
 utils/
   ├── __init__.py
   └── logger.py        # Logging utilities
 logs/                # Log files (auto-created)
    ├── trading_YYYYMMDD.log
    ├── trades_YYYYMMDD.csv
    └── errors_YYYYMMDD.log
```

---

## 🔍 Monitoring

### Console Output

```
2024-01-15 09:30:00 | INFO     | 🚀 Initializing XAU/USD Trading Bot
2024-01-15 09:30:01 | INFO     | ✅ Connected to MT5
2024-01-15 09:30:01 | INFO     | 📊 Signal: BUY (STRONG)
2024-01-15 09:30:01 | INFO     | 💵 Executing BUY | Volume: 0.02 | Entry: 2035.50
2024-01-15 09:30:01 | INFO     | ✅ Trade executed successfully | Ticket: 123456
```

### Log Files

- **trading_YYYYMMDD.log** - All bot activity
- **trades_YYYYMMDD.csv** - Trade history in CSV format
- **errors_YYYYMMDD.log** - Error messages only

---

## ⚠️ Risk Warning

**IMPORTANT:** This bot trades real money. Use with extreme caution:

1. **TEST ON DEMO FIRST** - Always test thoroughly on a demo account
2. **START SMALL** - Use minimum lot sizes (0.01) initially
3. **MONITOR CLOSELY** - Never leave the bot unattended for long periods
4. **MARKET CONDITIONS** - Bot performance varies with market volatility
5. **BROKER SPREADS** - High spreads can significantly impact profitability
6. **NO GUARANTEES** - Past performance does not guarantee future results

---

## 🐛 Troubleshooting

### MT5 Connection Issues

```
 MT5 initialization failed
```
- Ensure MT5 terminal is running
- Verify the path in `MT5_PATH` is correct
- Try running as Administrator

### Login Failed

```
 MT5 login failed
```
- Check login credentials in `.env`
- Verify server name matches exactly (case-sensitive)
- Ensure account is active and not in read-only mode

### Symbol Not Found

```
 Symbol XAUUSD not available
```
- Some brokers use different symbols (try GOLD, XAU/USD, etc.)
- Open the symbol in MarketWatch in MT5
- Check if the symbol is available for your account type

### No Trades Executing

- Check spread filter - wide spreads prevent trading
- Verify trading hours setting
- Check RSI is outside 35-65 range
- Ensure EMA trend direction matches signal

---

## 📈 Performance Tips

1. **Best Trading Hours:** 13:00-17:00 GMT (London/NY overlap)
2. **Avoid:** Major news releases, market open/close
3. **Spread:** Use an ECN broker with low spreads on XAU/USD
4. **Risk:** Start with 0.5-1% risk per trade
5. **VPS:** Consider running on a VPS for 24/7 operation

---

## 🔒 Safety Features

- ✅ Connection health monitoring
- ✅ Automatic reconnection on disconnect
- ✅ Daily loss limit protection
- ✅ Spread filter
- ✅ Trading hours filter
- ✅ Margin requirement check
- ✅ Max concurrent trades limit
- ✅ Graceful shutdown on Ctrl+C

---

## 📞 Support

For issues or questions:
1. Check log files in `logs/` directory
2. Review the Troubleshooting section
3. Verify all configuration settings

---

## 📜 License

This project is for educational purposes. Use at your own risk.

---

**⚡ Ready to trade? Start with a demo account!**
