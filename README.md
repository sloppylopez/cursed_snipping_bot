# ai slop, again

another *vibe coding* experiment that devolved into **AI-generated slop**.  
turns out, not even the AI that helped build it can make it profitable.

## outcome
- started with hope, ended with spaghetti.  
- profitability: negative.  
- vibe: unkillable.  

## what’s next
ditching the “intelligent” stuff.  
moving on to a **training bot that doesn’t use neural networks** —  
something that actually runs, instead of just “learning” forever.

> final verdict: fun idea, terrible business.

# 🚀 Snipper Bot - Ultra-Fast Binance New Listing Sniper Bot

A professional-grade Python trading bot that automatically detects and trades new coin listings on Binance with smart profit-taking strategies.

## 📋 Table of Contents

- [Features](#-features)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Project Structure](#-project-structure)
- [Development](#-development)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

## ✨ Features

- **⚡ Ultra-Fast Detection**: 3-second scan intervals with WebSocket support
- **🎯 Smart Profit Taking**: Partial profits at 25%, 50%, 100%, 200%, 500% gains
- **📉 Trailing Stop Loss**: Automatically protects profits as price rises
- **🛡️ Risk Management**: Daily trade limits, position sizing, stop losses
- **📊 Real-time Monitoring**: Live P&L tracking and position management
- **🔧 Configurable**: Extensive command-line options and environment variables
- **📱 Telegram Notifications**: Real-time alerts for trades, profits, and errors
- **🔄 Trade Consent**: Optional user approval for buy/sell trades via Telegram
- **🧪 Testnet Support**: Safe testing with fake money
- **📈 Database Tracking**: Complete trade history and performance analytics

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- Binance account with API keys
- Git

### Quick Install

```bash
# Clone the repository
git clone https://github.com/snipperbot/snipper-bot.git
cd snipper-bot

# Install the package
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

### Manual Install

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
python create_env.py
```

## ⚡ Quick Start

### 1. Set up API Keys

```bash
# Create environment file
python create_env.py
```

Or manually create a `.env` file:

```env
# Binance API Configuration
BINANCE_TESTNET_API_KEY=your_testnet_api_key
BINANCE_TESTNET_SECRET_KEY=your_testnet_secret_key
BINANCE_LIVE_API_KEY=your_live_api_key
BINANCE_LIVE_SECRET_KEY=your_live_secret_key

# Mode Selection
BINANCE_TESTNET=true

# Trading Configuration
ALLOCATION_PERCENTAGE=10
MAX_TRADES_PER_DAY=5
PROFIT_TAKE_PERCENTAGE=50
STOP_LOSS_PERCENTAGE=15

# Smart Profit Taking
TRAILING_STOP_ENABLED=true
TRAILING_STOP_PERCENTAGE=20
PARTIAL_TAKE_PROFIT=true

# Telegram Notifications (Optional)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
ENABLE_NOTIFICATIONS=true
```

### 2. Set up Telegram Notifications (Optional)

Get notifications on your phone when trades are executed:

1. **Create a Telegram Bot**:
   - Message `@BotFather` on Telegram
   - Send `/newbot` and follow the instructions
   - Copy the bot token

2. **Get Your Chat ID**:
   - Message `@userinfobot` on Telegram
   - Copy your user ID

3. **Add to .env file**:
   ```env
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   ENABLE_NOTIFICATIONS=true
   ```

4. **Test notifications**:
   ```bash
   python test_telegram.py
   ```

### 3. Set up Trade Consent (Optional)

The bot can be configured to ask for user consent before executing trades. This is useful for manual oversight of trading decisions.

### Enable Consent via Environment Variables:
```bash
# Enable consent for buy orders
REQUIRE_BUY_CONSENT=true

# Enable consent for sell orders  
REQUIRE_SELL_CONSENT=true

# Set consent timeout (default: 60 seconds)
CONSENT_TIMEOUT_SECONDS=30
```

### Enable Consent via Command Line:
```bash
# Require consent for buy orders only
python main.py --testnet --require-buy-consent

# Require consent for both buy and sell orders
python main.py --testnet --require-buy-consent --require-sell-consent --consent-timeout 30
```

### How Consent Works:
1. When the bot finds a new listing (if buy consent is enabled), it sends a Telegram message with trade details
2. You receive a message like: `🔄 CONSENT REQUEST: BUY 100.0 TESTUSDC @ $1.50 (ID: abc123)`
3. Reply with: `approve abc123` to approve or `reject abc123` to reject
4. If no response within the timeout period, the trade is automatically skipped

## 4. Test Consent Mechanism (Testnet Only)

Since testnet doesn't have real new listings, you can simulate them to test the consent mechanism:

### Enable Simulation via Environment Variables:
```bash
# Enable simulation mode (testnet only)
SIMULATE_NEW_LISTINGS=true
SIMULATION_INTERVAL_SECONDS=10
SIMULATION_SYMBOLS=TESTUSDC,DEMOUSDC,FAKEUSDC
```

### Enable Simulation via Command Line:
```bash
# Test consent with simulated listings every 10 seconds
python main.py --testnet --simulate-new-listings --simulation-interval 10 --require-buy-consent
```

### Use the Test Script:
```bash
# Manual consent test (without bot)
python scripts/test_consent_simulation.py --manual

# Full simulation test (with bot)
python scripts/test_consent_simulation.py --simulation
```

### Simulation Features:
- **Safe Testing**: No real orders are placed, only simulated
- **Configurable Timing**: Set how often to simulate new listings
- **Custom Symbols**: Define which symbols to simulate
- **Full Consent Flow**: Tests the complete consent request/response cycle
- **Clear Logging**: All simulated actions are clearly marked as tests
- **Database Isolation**: Simulated trades are recorded but don't appear in web dashboard
- **Clean Separation**: Only real Binance listings appear in "Recent Listings" section

## 5. Database Management

### Clean Database for Testing

When testing with fake listings and simulated trades, you can start with a clean database:

#### Option 1: Clean Database on Bot Startup
```bash
# Start bot with clean database option
python main.py --testnet --clean-database
```

#### Option 2: Use the Clean Database Script
```bash
# Clean all demo data from database
python scripts/clean_database.py

# Test the clean database functionality
python scripts/test_clean_database.py
```

#### Option 3: API Endpoint (Web Dashboard)
```bash
# Clean database via API
curl -X POST http://localhost:8000/api/bot/clean-database
```

#### Option 4: Database Class Method
```python
from snipper_bot.core.database import TradeDatabase

db = TradeDatabase()
result = db.clean_database()
print(f"Cleaned {result['listings']} listings and {result['trades']} trades")
```

### Database Cleaning Features:
- **Complete Reset**: Removes all listings, trades, and daily records
- **Auto-increment Reset**: Resets database counters for clean IDs
- **Safe Operation**: Won't delete database structure, only data
- **Logging**: Detailed logs of what was cleaned
- **WebSocket Notifications**: Real-time updates when database is cleaned
- **Multiple Access Methods**: CLI, API, script, and programmatic access

## 6. Start Trading

### 4. Run in Testnet Mode

```bash
# Basic testnet run
python main.py --testnet

# With custom settings
python main.py --testnet --profit-take 100 --allocation 15

# With notifications
python main.py --testnet --notifications
```

### 3. Run in Live Mode (BE CAREFUL!)

```bash
# Live trading with confirmation
python main.py --live --profit-take 200 --trailing-stop 25
```

## 🔧 Configuration

### Command Line Options

```bash
# Mode selection
--testnet              # Run in testnet mode (safe testing)
--live                 # Run in live mode (real money)

# Speed optimization
--scan-interval 3      # Scan every 3 seconds (default: 3)
--websocket           # Enable WebSocket (default: true)
--minimal-logging     # Minimal logging for speed
--verbose             # Verbose logging

# Trading parameters
--allocation 10       # USDC allocation % (default: 10)
--max-trades 10       # Max trades per day (default: 10)
--profit-take 50      # Take profit % (default: 50)
--stop-loss 15        # Stop loss % (default: 15)
--trailing-stop 20    # Trailing stop % (default: 20)
--partial-take        # Enable partial profit taking

# Database
--db-file trades.db   # Database file path

# Consent configuration
--require-buy-consent  # Require consent before buy trades
--require-sell-consent # Require consent before sell trades
--consent-timeout 60   # Consent timeout in seconds

# Shutdown behavior
--force-close-on-shutdown  # Force close all positions on shutdown (default: false)
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `BINANCE_TESTNET` | `false` | Run in testnet mode |
| `ALLOCATION_PERCENTAGE` | `10` | USDC allocation per trade |
| `PROFIT_TAKE_PERCENTAGE` | `50` | Take profit target |
| `STOP_LOSS_PERCENTAGE` | `15` | Stop loss level |
| `TRAILING_STOP_PERCENTAGE` | `20` | Trailing stop from peak |
| `SCAN_INTERVAL_SECONDS` | `3` | Scan interval in seconds |
| `REQUIRE_BUY_CONSENT` | `false` | Require consent for buy trades |
| `REQUIRE_SELL_CONSENT` | `false` | Require consent for sell trades |
| `CONSENT_TIMEOUT_SECONDS` | `60` | Consent request timeout |
| `SIMULATE_NEW_LISTINGS` | `false` | Simulate new listings for testing (testnet only) |
| `SIMULATION_INTERVAL_SECONDS` | `30` | Interval in seconds between simulated listings |
| `SIMULATION_SYMBOLS` | `TESTUSDC,DEMOUSDC,FAKEUSDC` | Comma-separated list of symbols to simulate |
| `FORCE_CLOSE_ON_SHUTDOWN` | `false` | Force close all positions when shutting down |

## 📊 Usage Examples

### Conservative Strategy
```bash
python main.py --testnet --profit-take 100 --trailing-stop 30 --allocation 5
```

### Aggressive Strategy
```bash
python main.py --testnet --profit-take 500 --trailing-stop 15 --allocation 20
```

### Balanced Approach
```bash
python main.py --testnet --profit-take 200 --trailing-stop 25 --partial-take
```

### Ultra-Fast Mode
```bash
python main.py --testnet --scan-interval 1 --minimal-logging
```

## 📁 Project Structure

```
snipper_bot/
├── src/
│   └── snipper_bot/
│       ├── __init__.py          # Package initialization
│       ├── core/                # Core bot components
│       │   ├── __init__.py
│       │   ├── bot.py           # Main bot logic
│       │   └── database.py      # Database operations
│       ├── strategies/          # Trading strategies
│       │   ├── __init__.py
│       │   └── fast_strategy.py # Smart profit taking
│       ├── clients/             # API clients
│       │   ├── __init__.py
│       │   └── fast_binance_client.py # Binance API client
│       ├── configs/             # Configuration
│       │   ├── __init__.py
│       │   └── optimized_config.py # Bot configuration
│       ├── utils/               # Utilities
│       │   ├── __init__.py
│       │   ├── logger.py        # Logging setup
│       │   └── helpers.py       # Helper functions
│       └── cli.py               # Command line interface
├── tests/                       # Test suite
│   ├── __init__.py
│   └── test_config.py
├── docs/                        # Documentation
├── main.py                      # Main entry point
├── setup.py                     # Package setup
├── pyproject.toml              # Modern Python packaging
├── requirements.txt            # Dependencies
├── create_env.py               # Environment setup
├── .env                        # Environment variables (create this)
└── README.md                   # This file
```

## 🛠️ Development

### Setup Development Environment

```bash
# Install with development dependencies
pip install -e ".[dev]"

# Or use the Makefile
make setup-dev
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Or use Makefile
make test
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/
mypy src/

# Or use Makefile
make format
make lint
```

### Building

```bash
# Build package
python -m build

# Or use Makefile
make build
```

### Available Make Commands

```bash
make help          # Show all available commands
make install       # Install package in development mode
make install-dev   # Install with development dependencies
make test          # Run tests
make lint          # Run linting checks
make format        # Format code
make clean         # Clean build artifacts
make build         # Build package
make run-testnet   # Run bot in testnet mode
make run-live      # Run bot in live mode (with confirmation)
```

## 🚨 Troubleshooting

### Environment Variables Issue

If you're experiencing issues with environment variables not being recognized in Cursor IDE (while they work in regular PowerShell), here are several solutions:

#### Quick Fix Options:

1. **Create a .env file** (Recommended):
   ```bash
   python create_env.py
   ```

2. **Use PowerShell script** (for Cursor IDE users):
   ```powershell
   .\set_env_vars.ps1
   ```

3. **Set variables manually in Cursor's terminal**:
   ```powershell
   $env:BINANCE_TESTNET_API_KEY = "your_api_key_here"
   ```

#### Why This Happens:
- IDE terminals don't always inherit system environment variables
- Windows environment variable inheritance can be inconsistent
- Cursor IDE may use a different shell environment

#### Verify the Fix:
```powershell
echo $env:BINANCE_TESTNET_API_KEY
```

### Common Issues

1. **API Key Errors**
   - Verify your API keys are correct
   - Check API permissions (trading enabled)
   - Ensure testnet keys for testnet mode

2. **Import Errors**
   - Make sure you're in the correct directory
   - Install the package: `pip install -e .`
   - Check Python version (3.8+ required)

3. **Database Errors**
   - Check file permissions
   - Ensure SQLite is available
   - Try deleting and recreating the database file

4. **WebSocket Connection Issues**
   - Check internet connection
   - Verify firewall settings
   - Try restarting the bot

## 📈 Performance

### Speed Optimizations

- **Scan Interval**: 3 seconds (vs 30s original)
- **Detection Time**: ~3 seconds (vs ~30s original)
- **Trade Execution**: ~0.5 seconds (vs ~2s original)
- **API Calls**: ~40/min (vs ~120/min original)
- **Memory Usage**: ~30MB (vs ~50MB original)

### Smart Profit Taking

The bot implements advanced profit-taking strategies:

- **Partial Profits**: Take 20% at 25%, 50%, 100%, 200%, 500% gains
- **Trailing Stops**: Protect profits by trailing 20% from peak
- **Peak Detection**: Track highest price for optimal exits
- **Risk Management**: Daily limits and position sizing

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This software is for educational and research purposes only. Trading cryptocurrencies involves substantial risk of loss and is not suitable for all investors. The high degree of leverage can work against you as well as for you. Before deciding to trade cryptocurrencies, you should carefully consider your investment objectives, level of experience, and risk appetite. The possibility exists that you could sustain a loss of some or all of your initial investment and therefore you should not invest money that you cannot afford to lose.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes and add tests
4. Run tests: `make test`
5. Commit your changes: `git commit -am 'Add feature'`
6. Push to the branch: `git push origin feature-name`
7. Submit a pull request

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/snipperbot/snipper-bot/issues)
- **Documentation**: [Read the Docs](https://snipperbot.readthedocs.io/)
- **Discussions**: [GitHub Discussions](https://github.com/snipperbot/snipper-bot/discussions)

---

**Happy Trading! 🚀** 
