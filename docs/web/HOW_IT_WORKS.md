# 🤖 How Snipper Bot Works - Complete Guide

## 📋 **The 3 Ways to Run Your Bot**

### 1️⃣ **`main.py` - Original CLI Bot**
```bash
python main.py --testnet
```
**What it does:**
- Runs the **original trading bot** in command line mode
- No web interface, just terminal output
- Perfect for automated trading without UI
- Logs everything to terminal

**When to use:**
- ✅ Running on a server without web access
- ✅ Automated trading scripts
- ✅ Testing bot logic quickly
- ✅ When you don't need a dashboard

---

### 2️⃣ **`web_server.py` - Web Dashboard Only**
```bash
python web_server.py --testnet
```
**What it does:**
- Starts **only the web dashboard** (no trading bot running)
- Shows data from the database
- Allows you to **start/stop the bot** from the web interface
- Dashboard runs at `http://localhost:8000`

**When to use:**
- ✅ You want to monitor from a web browser
- ✅ You prefer clicking buttons vs typing commands
- ✅ You want to start/stop trading from the web
- ✅ Remote monitoring from any device

---

### 3️⃣ **`start_dashboard.py` - One-Click Everything**
```bash
python start_dashboard.py
```
**What it does:**
- Sets up demo data automatically
- Installs missing dependencies
- Starts the web dashboard
- Does everything for you in one command

**When to use:**
- ✅ First time trying the bot
- ✅ You want the easiest setup
- ✅ Demo/testing purposes
- ✅ Quick showcase of features

---

## 🏗️ **Architecture Overview**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   main.py       │    │  web_server.py  │    │start_dashboard.py│
│                 │    │                 │    │                 │
│ ┌─────────────┐ │    │ ┌─────────────┐ │    │ ┌─────────────┐ │
│ │CLI Bot Only │ │    │ │Web UI Only  │ │    │ │ Auto Setup  │ │
│ │             │ │    │ │             │ │    │ │ + Web UI    │ │
│ │No Dashboard │ │    │ │+ Bot Control│ │    │ │             │ │
│ └─────────────┘ │    │ └─────────────┘ │    │ └─────────────┘ │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                     CORE COMPONENTS                            │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │FastTradingBot│  │ FastAPI Web  │  │   Database   │         │
│  │    Core      │  │  Dashboard   │  │   (SQLite)   │         │
│  │              │  │              │  │              │         │
│  │• Trading     │  │• Real-time   │  │• Trades      │         │
│  │• Monitoring  │  │• Controls    │  │• Positions   │         │
│  │• Strategies  │  │• Analytics   │  │• Listings    │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│         │                  │                  │                │
│         └──────────────────┼──────────────────┘                │
│                            │                                   │
│  ┌──────────────┐         │         ┌──────────────┐          │
│  │   Binance    │         │         │  Telegram    │          │
│  │     API      │         │         │ Notifications│          │
│  │              │         │         │              │          │
│  │• Testnet     │         │         │• Trade Alerts│          │
│  │• Live        │         │         │• P&L Updates │          │
│  │• WebSocket   │         │         │• Errors      │          │
│  └──────────────┘         │         └──────────────┘          │
│                            │                                   │
│                            ▼                                   │
│                   ┌──────────────┐                            │
│                   │   Browser    │                            │
│                   │  Dashboard   │                            │
│                   │              │                            │
│                   │• Tables      │                            │
│                   │• Charts      │                            │
│                   │• Controls    │                            │
│                   └──────────────┘                            │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 **How They Work Together**

### **Option A: CLI Only (Traditional)**
```bash
python main.py --testnet
```
- Bot runs ✅
- Web dashboard ❌
- Browser interface ❌

### **Option B: Web Dashboard + Manual Bot Control**
```bash
python web_server.py --testnet
# Open browser to http://localhost:8000
# Click "Start Bot" in the web interface
```
- Bot starts when you click "Start" ✅
- Web dashboard ✅
- Browser interface ✅

### **Option C: Integrated Mode (Both Together)**
```bash
python main.py --testnet --web
```
- Bot runs ✅
- Web dashboard ✅
- Browser interface ✅
- Everything in one process

### **Option D: One-Click Demo**
```bash
python start_dashboard.py
```
- Sets up demo data ✅
- Web dashboard ✅
- Bot controllable from web ✅

---

## 🤔 **Which Should I Use?**

### **For Learning/Testing:**
```bash
python start_dashboard.py
```
- Easiest to get started
- Includes demo data
- Shows all features

### **For Daily Trading:**
```bash
python web_server.py --testnet
```
- Start web dashboard
- Control bot from browser
- Monitor from anywhere

### **For Automation/Servers:**
```bash
python main.py --testnet
```
- Pure CLI mode
- No web overhead
- Logs to terminal

### **For Development:**
```bash
python main.py --testnet --web
```
- Everything in one process
- Easy debugging
- Full feature access

---

## 📊 **Data Flow**

```
1. Bot Logic (main.py components):
   ┌─> Scans for new listings every 3-30 seconds
   ├─> Executes trades when criteria met
   ├─> Monitors active positions
   ├─> Saves everything to database
   └─> Sends Telegram notifications

2. Web Dashboard (FastAPI):
   ┌─> Reads data from same database
   ├─> Shows real-time positions & P&L
   ├─> Displays trade history
   ├─> Provides bot start/stop controls
   └─> Updates via WebSocket every 5 seconds

3. Browser Interface:
   ┌─> Modern dashboard at localhost:8000
   ├─> Real-time charts and tables
   ├─> Mobile-friendly responsive design
   └─> Direct bot control buttons
```

## 🛠️ **Files Breakdown**

### **Core Bot Files:**
- `src/snipper_bot/core/bot.py` - Main trading logic
- `src/snipper_bot/strategies/fast_strategy.py` - Trading strategy
- `src/snipper_bot/clients/fast_binance_client.py` - Binance API
- `src/snipper_bot/core/database.py` - Data storage

### **Web Interface Files:**
- `src/snipper_bot/web/api.py` - FastAPI backend
- `src/snipper_bot/web/templates/dashboard.html` - Web UI
- `src/snipper_bot/web/static/dashboard.js` - Frontend logic

### **Entry Point Scripts:**
- `main.py` - CLI bot launcher
- `web_server.py` - Web dashboard launcher  
- `start_dashboard.py` - One-click setup

---

## 🎯 **Common Use Cases**

### **"I want to try the bot first time"**
```bash
python start_dashboard.py
```

### **"I want to trade and monitor from browser"**
```bash
python web_server.py --testnet
# Open browser, click "Start Bot"
```

### **"I want everything in terminal"**
```bash
python main.py --testnet
```

### **"I want both web and CLI together"**
```bash
python main.py --testnet --web
```

---

## 🔧 **Configuration**

All three scripts use the **same configuration**:
- `.env` file for API keys
- Command line arguments for trading parameters
- Same database file (`trades.db`)
- Same Telegram settings

**The only difference** is how you interact with the bot:
- **CLI**: Terminal text output
- **Web**: Browser dashboard
- **Hybrid**: Both interfaces

---

## 🚀 **Quick Start Recommendation**

1. **First time?** Run: `python start_dashboard.py`
2. **Like the web interface?** Use: `python web_server.py --testnet`
3. **Prefer command line?** Use: `python main.py --testnet`
4. **Want both?** Use: `python main.py --testnet --web`

The bot's **core functionality is identical** in all cases - only the interface changes!