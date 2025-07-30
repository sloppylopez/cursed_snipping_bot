# Binance New Listing Trading Bot

> ⚠️ **🚨 CRITICAL WARNING: READ [DISCLAIMER.md](DISCLAIMER.md) BEFORE USING THIS SOFTWARE** ⚠️
> 
> **This software involves EXTREME financial risk. You can lose ALL of your invested capital.**
> 
> **By using this software, you acknowledge that you have read and agree to the terms in [DISCLAIMER.md](DISCLAIMER.md)**

A professional-grade Python trading bot that automatically detects and trades new coin listings on Binance. The bot monitors for new listings using WebSocket connections and REST API calls, then executes trades based on configurable parameters.

**⚠️ USE AT YOUR OWN RISK - EDUCATIONAL PURPOSES ONLY**

## Features

- **Real-time Monitoring**: Uses Binance WebSocket API to detect new listings instantly
- **Automated Trading**: Automatically buys new listings with configurable position sizing
- **Risk Management**: Built-in stop-loss and take-profit mechanisms
- **Position Monitoring**: Continuous monitoring of active positions
- **Database Tracking**: SQLite database to track all trades and listings
- **Configurable Parameters**: Extensive configuration options for trading strategy
- **Professional Logging**: Comprehensive logging with rotation and retention
- **Graceful Shutdown**: Proper cleanup and position management on shutdown

## Prerequisites

- Python 3.8 or higher
- Binance account with API access
- USDC balance for trading
- Basic understanding of cryptocurrency trading

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd snipper_bot
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables** (Choose one method):

   **Method 1: Secure Setup (Recommended)**
   ```bash
   python setup_env.py
   ```
   This will help you set up system environment variables securely.

   **Method 2: Manual Setup**
   ```bash
   cp env_example.txt .env
   ```
   Then edit `.env` file with your actual API credentials.
   
   ⚠️ **IMPORTANT**: Never commit `.env` file to git!

## Configuration

### Required Settings

1. **Binance API Credentials**:
   - Get your API key and secret from [Binance](https://www.binance.com/en/my/settings/api-management)
   - Enable spot trading permissions
   - Set `BINANCE_TESTNET=true` for testing
   
       **Security Note**: The bot supports two methods for storing API credentials:
    - **System Environment Variables** (Maximum Security): Store credentials in your system environment, .env file contains only references (${VARIABLE_NAME})
    - **Direct .env File** (Less Secure): Store credentials directly in .env file (never commit to git)

2. **Trading Parameters**:
   - `ALLOCATION_PERCENTAGE`: Percentage of USDC to use per trade (default: 10%)
   - `MAX_TRADES_PER_DAY`: Maximum number of trades per day (default: 5)
   - `PROFIT_TAKE_PERCENTAGE`: Take profit percentage (default: 20%)
   - `STOP_LOSS_PERCENTAGE`: Stop loss percentage (default: 10%)

3. **Risk Management**:
   - `MAX_POSITION_SIZE_USDC`: Maximum position size in USDC (default: 100)
   - `MIN_POSITION_SIZE_USDC`: Minimum position size in USDC (default: 10)

### Optional Settings

- `SCAN_INTERVAL_SECONDS`: How often to scan for new listings (default: 30)
- `MIN_VOLUME_24H`: Minimum 24h volume requirement (default: 100,000 USDC)
- `MIN_MARKET_CAP`: Minimum market cap requirement (default: 1,000,000 USDC)

## 🚨 Environment Variables Issue Fix

If you're experiencing issues with environment variables not being recognized in Cursor IDE (while they work in regular PowerShell), here are several solutions:

### Quick Fix Options:

1. **Create a .env file** (Recommended):
   - Copy the contents from `env_example.txt`
   - Create a new file called `.env` in your project root
   - Replace the `${VARIABLE_NAME}` placeholders with your actual values

2. **Use the PowerShell script**:
   ```powershell
   .\set_env_vars.ps1
   ```

3. **Use the batch file**:
   ```cmd
   setup_env.bat
   ```

4. **Set variables manually in Cursor's terminal**:
   ```powershell
   $env:BINANCE_TESTNET_API_KEY = "your_api_key_here"
   $env:BINANCE_TESTNET_SECRET_KEY = "your_secret_key_here"
   $env:BINANCE_TESTNET = "true"
   ```

### Why this happens:
- Cursor's integrated terminal doesn't always inherit system environment variables
- The bot is designed to use system environment variables for security
- Different terminals can have different environment contexts

### Verification:
After setting up, verify with:
```powershell
echo $env:BINANCE_TESTNET_API_KEY
```

## Usage

### Quick Start (Recommended)

Use the simple wrapper script for easy configuration:

```bash
# Interactive mode - choose your options
python run_bot.py

# Direct mode selection
python run_bot.py testnet    # Safe testing mode
python run_bot.py live       # Real money mode
python run_bot.py custom     # Custom configuration
```

### Advanced Command Line Usage

For advanced users, run directly with command line arguments:

```bash
# Testnet mode (safe testing)
python main.py --testnet

# Live mode (real money)
python main.py --live

# Custom parameters
python main.py --testnet --allocation 5 --max-trades 3 --profit-take 15

# Custom API keys
python main.py --live --api-key YOUR_KEY --secret-key YOUR_SECRET

# Custom scan interval
python main.py --testnet --scan-interval 60
```

### Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--testnet` | Run in testnet mode (safe testing) | - |
| `--live` | Run in live mode (real money) | - |
| `--api-key` | Binance API key | From .env |
| `--secret-key` | Binance secret key | From .env |
| `--allocation` | USDC allocation percentage | 10 |
| `--max-trades` | Maximum trades per day | 5 |
| `--profit-take` | Take profit percentage | 20 |
| `--stop-loss` | Stop loss percentage | 10 |
| `--max-position` | Max position size (USDC) | 100 |
| `--min-position` | Min position size (USDC) | 10 |
| `--scan-interval` | Scan interval (seconds) | 30 |
| `--min-volume` | Min 24h volume | 100000 |
| `--min-market-cap` | Min market cap | 1000000 |
| `--log-level` | Log level (DEBUG/INFO/WARNING/ERROR) | INFO |
| `--log-file` | Log file path | trading_bot.log |
| `--db-file` | Database file path | trades.db |

### Testing Mode

The testnet mode uses Binance's test environment with fake money for safe testing.

### Production Mode

The live mode trades with real money. Always test thoroughly on testnet first!

## How It Works

### 1. New Listing Detection

The bot continuously monitors Binance for new USDC coin listings through:
- WebSocket connections for real-time updates
- Periodic REST API calls to scan for new USDC symbols
- Comparison with known symbol list

### 2. Trading Strategy

When a new listing is detected:

1. **Evaluation**: Checks if the listing meets criteria:
   - Minimum volume requirements
   - Trading status
   - Daily trade limits
   - Available balance

2. **Position Sizing**: Calculates optimal position size based on:
   - Available USDC balance
   - Allocation percentage
   - Position size limits

3. **Order Execution**: Places market buy orders immediately

### 3. Position Management

Active positions are continuously monitored for:
- **Take Profit**: Automatically sells when profit target is reached
- **Stop Loss**: Automatically sells when loss limit is reached
- **Status Updates**: Logs current P&L and position status

## File Structure

```
snipper_bot/
├── main.py                 # Main bot script with CLI
├── run_bot.py             # Simple wrapper script
├── setup_env.py           # Environment setup helper
├── config.py              # Configuration management
├── database.py            # SQLite database operations
├── binance_client.py      # Binance API wrapper
├── trading_strategy.py    # Trading logic and strategy
├── requirements.txt       # Python dependencies
├── env_example.txt        # Environment variables template
├── README.md             # This file
└── .env                  # Your configuration (create this)
```

## Database Schema

The bot uses SQLite to track:

- **new_listings**: Detected new listings with metadata
- **trades**: All executed trades with P&L tracking
- **daily_trades**: Daily trade count limits

## Logging

The bot provides comprehensive logging:
- Console output with colored formatting
- File logging with daily rotation
- 7-day log retention
- Different log levels (INFO, DEBUG, ERROR)

## ⚠️ **CRITICAL RISK WARNINGS**

**🚨 BEFORE USING THIS BOT, YOU MUST READ THE [DISCLAIMER.md](DISCLAIMER.md) FILE**

This bot involves **real money trading** and is **extremely risky**:

1. **Cryptocurrency trading is highly risky**
2. **New listings can be extremely volatile**
3. **Past performance doesn't guarantee future results**
4. **Only trade with money you can afford to lose**
5. **Test thoroughly on testnet before using real funds**
6. **You can lose ALL of your invested capital**

**By using this software, you acknowledge that you have read and agree to the terms in [DISCLAIMER.md](DISCLAIMER.md)**

## Best Practices

1. **Start Small**: Begin with small position sizes
2. **Monitor Closely**: Keep an eye on the bot's performance
3. **Adjust Parameters**: Fine-tune based on market conditions
4. **Regular Backups**: Backup your database regularly
5. **Stay Updated**: Keep dependencies and bot code updated

## Troubleshooting

### Common Issues

1. **API Connection Errors**:
   - Check API credentials
   - Verify API permissions
   - Ensure internet connection

2. **Insufficient Balance**:
   - Check USDC balance
   - Adjust position size limits
   - Verify minimum balance requirements

3. **No New Listings Detected**:
   - Check scan interval settings
   - Verify symbol filtering
   - Review log files for errors

### Getting Help

- Check the log files for detailed error messages
- Review the configuration parameters
- Test on Binance testnet first
- Monitor the bot's performance closely

## ⚖️ **Legal Disclaimer**

**🚨 CRITICAL: READ [DISCLAIMER.md](DISCLAIMER.md) BEFORE USING THIS SOFTWARE**

This software is for **educational and personal use only**. By using this software, you acknowledge that:

- **You have read and agree to the terms in [DISCLAIMER.md](DISCLAIMER.md)**
- **You understand the extreme risks involved in cryptocurrency trading**
- **You are responsible for complying with all applicable laws and regulations**
- **You are responsible for understanding tax implications**
- **You are responsible for managing your own risk**
- **You are responsible for making informed trading decisions**
- **You are trading with money you can afford to lose**

**The author(s) are NOT responsible for any financial losses incurred through the use of this software.**

**By downloading, installing, or using this software, you acknowledge that you have read, understood, and agree to be bound by the disclaimer.**

## 📄 **License**

This project is provided **as-is for educational purposes only**. 

**Use at your own risk.**

**By using this software, you acknowledge that you have read, understood, and agree to be bound by the terms in [DISCLAIMER.md](DISCLAIMER.md).**

## Contributing

Contributions are welcome! Please:
1. Test thoroughly
2. Follow existing code style
3. Add appropriate documentation
4. Include error handling
5. Test on testnet first

---

**Happy Trading! 🚀** 