# Snipper Bot Web Dashboard

A modern, real-time web interface for the Snipper Bot cryptocurrency trading system.

## 🌟 Features

### 📊 Real-Time Dashboard
- **Live Bot Status**: Monitor bot state, mode (TESTNET/LIVE), and uptime
- **Account Balance**: Real-time USDC balance tracking
- **Performance Metrics**: Total P&L, daily trade count, active positions
- **WebSocket Updates**: Automatic real-time data refresh every 5 seconds

### 📈 Trading Monitoring
- **Active Positions**: Live tracking with current P&L and price updates
- **Trade History**: Complete transaction log with profit/loss analysis
- **New Listings**: Recent cryptocurrency listings detected by the bot
- **Daily Statistics**: Performance analytics and trading patterns

### 🎛️ Bot Controls
- **Start/Stop Bot**: Control bot execution directly from the web interface
- **Configuration Management**: Adjust trading parameters in real-time
- **Settings Persistence**: Configuration changes saved automatically

### 📱 Modern UI/UX
- **Dark Theme**: Easy on the eyes for long trading sessions
- **Responsive Design**: Works on desktop, tablet, and mobile devices
- **Real-Time Charts**: Visual P&L tracking with Chart.js
- **Bootstrap 5**: Modern, professional interface design

## 🚀 Quick Start

### Option 1: Web Dashboard Only
```bash
# Start the web server
python web_server.py --testnet

# Or for live trading (careful!)
python web_server.py --live --host 0.0.0.0 --port 8080
```

### Option 2: Integrated with Main Bot
```bash
# Start bot with web dashboard
python main.py --testnet --web

# Custom host and port
python main.py --testnet --web --web-host 0.0.0.0 --web-port 8080
```

### Option 3: Demo Mode (Recommended for First Try)
```bash
# Add demo data to see the dashboard in action
python demo_web.py

# Start web server with demo data
python web_server.py --testnet

# When done testing, clean up demo data
python clean_demo_data.py
```

## 🔧 Installation

1. **Install Dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure Environment**:
```bash
# Copy environment template
cp env_example.txt .env

# Edit .env with your API keys
```

3. **Run the Web Server**:
```bash
python web_server.py --testnet
```

4. **Open Dashboard**:
Navigate to `http://localhost:8000` in your browser

## 📋 API Endpoints

### Status & Monitoring
- `GET /api/status` - Bot status and metrics
- `GET /api/positions` - Active trading positions
- `GET /api/trades?limit=50` - Recent trades
- `GET /api/listings?hours=24` - Recent new listings

### Bot Control
- `POST /api/bot/start` - Start the trading bot
- `POST /api/bot/stop` - Stop the trading bot

### Configuration
- `GET /api/config` - Get current configuration
- `POST /api/config` - Update bot configuration

### Real-Time Updates
- `WebSocket /ws` - Real-time data updates

## 📚 Interactive API Documentation

FastAPI automatically generates beautiful, interactive documentation for all endpoints:

### 🔥 Swagger UI (Interactive)
```
http://localhost:8000/docs
```
- **Interactive interface** - Try API calls directly in your browser
- **"Try it out" buttons** to test endpoints live
- **Request/response examples** with real data
- **Authentication testing** if configured

### 📖 ReDoc (Clean Documentation)
```
http://localhost:8000/redoc
```
- **Clean, readable format** - Better for documentation reading
- **Scrollable layout** with organized sections
- **Professional presentation** for sharing with team

### 🔧 OpenAPI Schema (Developer Tools)
```
http://localhost:8000/openapi.json
```
- **Raw API specification** in OpenAPI 3.0 format
- **For integration tools** like Postman, Insomnia
- **Code generation** for client libraries

> **💡 Pro Tip**: The interactive docs at `/docs` let you test all API endpoints without any additional tools!

## ⚙️ Configuration Parameters

The web interface allows you to modify these trading parameters:

| Parameter | Description | Default |
|-----------|-------------|---------|
| **Allocation Percentage** | % of balance per trade | 10% |
| **Max Trades Per Day** | Daily trade limit | 10 |
| **Profit Take Percentage** | Take profit target | 50% |
| **Stop Loss Percentage** | Stop loss threshold | 15% |
| **Trailing Stop Percentage** | Trailing stop distance | 20% |
| **Scan Interval** | New listing scan frequency | 3 seconds |
| **Minimal Logging** | Reduced logging for speed | Auto |

## 🔒 Security Considerations

### Local Access Only (Default)
- Web server binds to `127.0.0.1` (localhost only)
- No external access by default
- Suitable for running on your local machine

### Remote Access (Advanced)
```bash
# Allow external connections (use with caution)
python web_server.py --host 0.0.0.0 --port 8000
```

**⚠️ Warning**: Only use `--host 0.0.0.0` on trusted networks. Consider:
- VPN access for remote monitoring
- Reverse proxy with authentication (nginx/Apache)
- Firewall rules to restrict access

## 📱 Usage Examples

### Development/Testing
```bash
# Start in testnet mode for safe testing
python web_server.py --testnet
```

### Production Monitoring
```bash
# Start with live configuration
python web_server.py --live --host 127.0.0.1 --port 8000
```

### Remote Monitoring Setup
```bash
# Using SSH tunnel for secure remote access
ssh -L 8000:localhost:8000 user@your-server
python web_server.py --testnet
# Access via http://localhost:8000 on your local machine
```

## 🎯 Dashboard Sections

### 1. Bot Status Panel
- Current bot state (Running/Stopped)
- Trading mode (TESTNET/LIVE)
- System uptime and connection status
- Quick start/stop controls

### 2. Metrics Overview
- **USDC Balance**: Available trading funds
- **Total P&L**: Overall profit/loss
- **Daily Trades**: Current day's trade count vs limit
- **Active Positions**: Number of open trades

### 3. Active Positions Table
- Symbol and entry details
- Current price and P&L
- Real-time profit/loss tracking
- Entry timestamps

### 4. Trade History
- Complete transaction log
- Buy/sell orders with outcomes
- Profit/loss analysis
- Trade status tracking

### 5. Configuration Panel
- Real-time parameter adjustment
- Instant configuration updates
- Validation and error handling

## 🔧 Troubleshooting

### Web Server Won't Start
```bash
# Check if port is in use
netstat -an | grep 8000

# Try different port
python web_server.py --port 8001
```

### Ctrl+C Not Stopping Server
- The server should now stop gracefully with Ctrl+C
- If still having issues, try: `pkill -f "python.*web_server"`
- Or close the terminal window and restart

### API Errors for Trading Pairs
```bash
# Clean up demo data that might have invalid symbols
python clean_demo_data.py

# Add fresh demo data with real trading pairs
python demo_web.py
```

### Connection Issues
- Verify `.env` file configuration
- Check API key permissions
- Ensure proper network connectivity

### WebSocket Disconnects
- Check browser console for errors
- Verify firewall/proxy settings
- Try refreshing the page

### Demo Data Management
```bash
# Add demo data for testing
python demo_web.py

# Remove all demo data
python clean_demo_data.py

# Check what's in the database
sqlite3 trades.db "SELECT * FROM new_listings;"
```

## 🔄 Integration with Existing Bot

The web interface runs alongside your existing bot or can control it remotely:

1. **Separate Process**: Run `web_server.py` while bot runs independently
2. **Integrated Mode**: Use `--web` flag with `main.py` for unified control
3. **Remote Monitoring**: Access web dashboard from any device on network

## 📊 Performance

- **Real-time Updates**: 5-second WebSocket refresh cycle
- **Minimal Overhead**: Async FastAPI for high performance
- **Efficient Database**: SQLite with optimized queries
- **Responsive UI**: Chart.js for smooth data visualization

## 🛠️ Development

### Adding Custom Features
```python
# Extend API endpoints in src/snipper_bot/web/api.py
@app.get("/api/custom")
async def custom_endpoint():
    return {"custom": "data"}
```

### Frontend Customization
- Edit `src/snipper_bot/web/templates/dashboard.html`
- Modify `src/snipper_bot/web/static/dashboard.js`
- Add custom CSS styles

## 📈 Future Enhancements

- [ ] Multi-timeframe charts
- [ ] Advanced analytics dashboard
- [ ] Mobile app integration
- [ ] Email/SMS notifications
- [ ] Strategy backtesting UI
- [ ] Multi-exchange support
- [ ] User authentication system

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the main bot documentation
3. Open an issue with detailed error information

---

**⚠️ Disclaimer**: This trading bot involves financial risk. Always test thoroughly in TESTNET mode before using real funds. Use at your own risk.