# PowerShell script to set environment variables for Cursor IDE
# Run this script in Cursor's terminal to set your environment variables

Write-Host "Setting up environment variables for Binance Trading Bot..." -ForegroundColor Green

# Check if variables are already set in system environment
$testnet_api_key = [Environment]::GetEnvironmentVariable("BINANCE_TESTNET_API_KEY", "User")
$testnet_secret_key = [Environment]::GetEnvironmentVariable("BINANCE_TESTNET_SECRET_KEY", "User")

if ($testnet_api_key) {
    Write-Host "✅ Found BINANCE_TESTNET_API_KEY in system environment" -ForegroundColor Green
    $env:BINANCE_TESTNET_API_KEY = $testnet_api_key
} else {
    Write-Host "❌ BINANCE_TESTNET_API_KEY not found in system environment" -ForegroundColor Red
    Write-Host "Please enter your Binance Testnet API Key:" -ForegroundColor Yellow
    $env:BINANCE_TESTNET_API_KEY = Read-Host
}

if ($testnet_secret_key) {
    Write-Host "✅ Found BINANCE_TESTNET_SECRET_KEY in system environment" -ForegroundColor Green
    $env:BINANCE_TESTNET_SECRET_KEY = $testnet_secret_key
} else {
    Write-Host "❌ BINANCE_TESTNET_SECRET_KEY not found in system environment" -ForegroundColor Red
    Write-Host "Please enter your Binance Testnet Secret Key:" -ForegroundColor Yellow
    $env:BINANCE_TESTNET_SECRET_KEY = Read-Host
}

# Set other optional variables
$env:BINANCE_TESTNET = "true"
$env:ALLOCATION_PERCENTAGE = "10"
$env:MAX_TRADES_PER_DAY = "5"
$env:PROFIT_TAKE_PERCENTAGE = "20"
$env:STOP_LOSS_PERCENTAGE = "10"
$env:SCAN_INTERVAL_SECONDS = "30"
$env:MIN_VOLUME_24H = "100000"
$env:MIN_MARKET_CAP = "1000000"
$env:MAX_POSITION_SIZE_USDC = "100"
$env:MIN_POSITION_SIZE_USDC = "10"
$env:WEBSOCKET_TIMEOUT = "30"
$env:RECONNECT_DELAY = "5"
$env:LOG_LEVEL = "INFO"
$env:LOG_FILE = "trading_bot.log"
$env:DATABASE_FILE = "trades.db"
$env:ENABLE_NOTIFICATIONS = "false"

Write-Host "✅ Environment variables set successfully!" -ForegroundColor Green
Write-Host "You can now run your bot with: python main.py" -ForegroundColor Cyan
Write-Host ""
Write-Host "To verify, run: echo `$env:BINANCE_TESTNET_API_KEY" -ForegroundColor Yellow 