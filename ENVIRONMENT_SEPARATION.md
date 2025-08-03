# Environment Separation Implementation

## Overview

This document describes the implementation of environment separation between testnet and live trading in the Snipper Bot. This feature allows the bot to seamlessly switch between testnet and live modes while keeping trades properly separated in the database.

## Problem Solved

Previously, the bot stored all trades in the same database table without distinguishing between testnet and live environments. This made it impossible to:
- Switch between testnet and live modes seamlessly
- View trades specific to each environment
- Maintain separate statistics for each environment
- Avoid confusion between test and real trades

## Solution Implemented

### 1. Database Schema Changes

**File: `src/snipper_bot/core/database.py`**

- Added `environment` column to the `trades` table
- Default value: `'testnet'`
- Automatically migrates existing databases by adding the column if it doesn't exist

```sql
ALTER TABLE trades ADD COLUMN environment TEXT DEFAULT 'testnet';
```

### 2. Enhanced Database Methods

**New Methods Added:**
- `get_trades_by_environment(environment, limit)` - Get trades for specific environment
- `get_trade_environment_stats()` - Get trade count statistics by environment
- `get_daily_trade_count(date, environment)` - Get daily trades filtered by environment

**Updated Methods:**
- `record_trade()` - Now accepts `environment` parameter
- `get_open_trades()` - Now accepts optional `environment` filter

### 3. Strategy Integration

**File: `src/snipper_bot/strategies/fast_strategy.py`**

Updated all trade recording calls to include the current environment:
- `record_trade_sync()` - Passes environment based on `config.BINANCE_TESTNET`
- `record_sell_trade_sync()` - Passes environment for sell trades
- Environment is automatically set to `'testnet'` or `'live'` based on configuration

### 4. Web API Enhancements

**File: `src/snipper_bot/web/api.py`**

**New Endpoints:**
- `GET /api/trades/environment-stats` - Get trade statistics by environment
- `GET /api/trades?environment=testnet|live` - Filter trades by environment
- `GET /api/trades/daily?environment=testnet|live` - Filter daily stats by environment

**Updated Models:**
- `TradeInfo` - Added `environment` field
- `BotStatus` - Shows environment-specific daily trade counts

### 5. Web Dashboard Updates

**File: `src/snipper_bot/web/templates/dashboard.html`**
- Added "Environment" column to trades table

**File: `src/snipper_bot/web/static/dashboard.js`**
- Updated `updateTradesTable()` to display environment badges
- Updated `loadTrades()` to load trades for current environment
- Environment badges: Yellow for testnet, Red for live

### 6. Demo Data Updates

Updated all demo data scripts to include environment parameter:
- `scripts/add_demo_data_to_db.py`
- `scripts/start_dashboard.py`
- `scripts/test_clean_database.py`

## Usage Examples

### 1. Running in Testnet Mode
```bash
python main.py --testnet
```
- All trades recorded with `environment = 'testnet'`
- Dashboard shows testnet trades only
- Yellow environment badges

### 2. Running in Live Mode
```bash
python main.py --live
```
- All trades recorded with `environment = 'live'`
- Dashboard shows live trades only
- Red environment badges

### 3. Switching Between Modes
```bash
# Start in testnet
python main.py --testnet

# Stop bot, change config, restart in live
python main.py --live
```
- Previous testnet trades remain in database
- New live trades are recorded separately
- Dashboard automatically shows correct environment

### 4. API Usage

**Get testnet trades:**
```bash
curl "http://localhost:8000/api/trades?environment=testnet"
```

**Get live trades:**
```bash
curl "http://localhost:8000/api/trades?environment=live"
```

**Get environment statistics:**
```bash
curl "http://localhost:8000/api/trades/environment-stats"
```

## Testing

**Test Script: `scripts/test_environment_separation.py`**

This script verifies that:
- Trades are properly separated by environment
- Environment-specific queries work correctly
- Daily trade counts are accurate per environment
- Environment statistics are calculated correctly

Run the test:
```bash
python scripts/test_environment_separation.py
```

Expected output:
```
🧪 Testing Environment Separation
==================================================
🧹 Cleaning database...
📝 Adding testnet trades...
📝 Adding live trades...
🔍 Testing environment-specific queries...
   Testnet trades: 3
   Live trades: 3
📊 Testing daily trade counts...
   Testnet trades today: 3
   Live trades today: 3
   Total trades today: 6
📈 Testing environment statistics...
   Environment stats: {'live': 3, 'testnet': 3}
✅ Verification:
   ✓ Trade counts are correct
   ✓ Daily counts are correct
   ✓ Environment stats are correct
🎉 Environment separation test completed!
```

## Benefits

1. **Seamless Mode Switching**: Can switch between testnet and live without data confusion
2. **Clear Data Separation**: Test and real trades are clearly distinguished
3. **Environment-Specific Analytics**: View statistics for each environment separately
4. **Improved Safety**: Reduces risk of confusion between test and real trades
5. **Better User Experience**: Dashboard clearly shows which environment is active

## Migration

Existing databases are automatically migrated:
- The `environment` column is added with default value `'testnet'`
- Existing trades are marked as testnet (safe default)
- No data loss occurs during migration

## Future Enhancements

Potential improvements:
1. **Environment-specific configuration files**
2. **Separate database files per environment**
3. **Environment switching via web interface**
4. **Environment-specific notifications**
5. **Cross-environment trade comparison tools**

## Conclusion

The environment separation feature makes the Snipper Bot much more practical and safe to use. Users can now confidently switch between testnet and live modes while maintaining clear separation of their trading data. This is essential for a trading bot that needs to be both safe for testing and reliable for live trading. 