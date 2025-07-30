@echo off
echo Setting up environment variables for Binance Trading Bot...

REM Check if variables exist in system environment
for /f "tokens=2*" %%a in ('reg query "HKCU\Environment" /v BINANCE_TESTNET_API_KEY 2^>nul') do set "EXISTING_API_KEY=%%b"
for /f "tokens=2*" %%a in ('reg query "HKCU\Environment" /v BINANCE_TESTNET_SECRET_KEY 2^>nul') do set "EXISTING_SECRET_KEY=%%b"

if defined EXISTING_API_KEY (
    echo Found BINANCE_TESTNET_API_KEY in system environment
    set BINANCE_TESTNET_API_KEY=%EXISTING_API_KEY%
) else (
    echo BINANCE_TESTNET_API_KEY not found in system environment
    set /p BINANCE_TESTNET_API_KEY="Please enter your Binance Testnet API Key: "
)

if defined EXISTING_SECRET_KEY (
    echo Found BINANCE_TESTNET_SECRET_KEY in system environment
    set BINANCE_TESTNET_SECRET_KEY=%EXISTING_SECRET_KEY%
) else (
    echo BINANCE_TESTNET_SECRET_KEY not found in system environment
    set /p BINANCE_TESTNET_SECRET_KEY="Please enter your Binance Testnet Secret Key: "
)

REM Set other variables
set BINANCE_TESTNET=true
set ALLOCATION_PERCENTAGE=10
set MAX_TRADES_PER_DAY=5
set PROFIT_TAKE_PERCENTAGE=20
set STOP_LOSS_PERCENTAGE=10
set SCAN_INTERVAL_SECONDS=30
set MIN_VOLUME_24H=100000
set MIN_MARKET_CAP=1000000
set MAX_POSITION_SIZE_USDC=100
set MIN_POSITION_SIZE_USDC=10
set WEBSOCKET_TIMEOUT=30
set RECONNECT_DELAY=5
set LOG_LEVEL=INFO
set LOG_FILE=trading_bot.log
set DATABASE_FILE=trades.db
set ENABLE_NOTIFICATIONS=false

echo Environment variables set successfully!
echo You can now run your bot with: python main.py
echo.
echo To verify, run: echo %BINANCE_TESTNET_API_KEY% 