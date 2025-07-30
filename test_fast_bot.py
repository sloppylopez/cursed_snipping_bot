#!/usr/bin/env python3
"""
Test script for the fast bot to verify it works correctly
"""

import asyncio
import sys
from config_optimized import OptimizedConfig
from binance_client_fast import FastBinanceClient
from trading_strategy_fast import FastTradingStrategy
from database import TradeDatabase

async def test_fast_bot():
    """Test the fast bot components"""
    print("🧪 Testing Fast Bot Components...")
    print("=" * 50)
    
    try:
        # Test config
        print("1. Testing configuration...")
        config = OptimizedConfig()
        print(f"   ✅ Config loaded successfully")
        print(f"   📊 Testnet mode: {config.BINANCE_TESTNET}")
        print(f"   ⚡ Scan interval: {config.SCAN_INTERVAL_SECONDS}s")
        print(f"   🔍 Minimal logging: {config.MINIMAL_LOGGING}")
        print(f"   🗄️ Database file: {config.DATABASE_FILE}")
        
        # Test database
        print("\n2. Testing database...")
        db = TradeDatabase(config.DATABASE_FILE)
        print(f"   ✅ Database initialized successfully")
        
        # Test client (without API keys for now)
        print("\n3. Testing client structure...")
        if config.BINANCE_API_KEY and config.BINANCE_SECRET_KEY:
            client = FastBinanceClient(config.BINANCE_API_KEY, config.BINANCE_SECRET_KEY, config)
            print(f"   ✅ Client created successfully")
            print(f"   🔌 WebSocket enabled: {config.WEBSOCKET_ENABLED}")
        else:
            print(f"   ⚠️ No API keys found - skipping client test")
        
        # Test strategy
        print("\n4. Testing strategy...")
        if config.BINANCE_API_KEY and config.BINANCE_SECRET_KEY:
            strategy = FastTradingStrategy(client, db, config)
            print(f"   ✅ Strategy created successfully")
        else:
            print(f"   ⚠️ No API keys found - skipping strategy test")
        
        print("\n✅ All tests passed!")
        print("\n🚀 To run the fast bot:")
        print("   python main_fast.py --testnet")
        print("\n📖 For more options:")
        print("   python main_fast.py --help")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_fast_bot())
    sys.exit(0 if success else 1) 