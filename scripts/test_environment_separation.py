#!/usr/bin/env python3
"""
Test script to verify environment separation between testnet and live trades
"""

import os
import sys
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from snipper_bot.core.database import TradeDatabase
from snipper_bot.configs.optimized_config import OptimizedConfig


def test_environment_separation():
    """Test that trades are properly separated by environment"""
    print("🧪 Testing Environment Separation")
    print("=" * 50)
    
    config = OptimizedConfig()
    db = TradeDatabase(config.DATABASE_FILE)
    
    # Clean database first
    print("🧹 Cleaning database...")
    db.clean_database()
    
    # Add testnet trades
    print("\n📝 Adding testnet trades...")
    db.record_trade("BTCUSDC", "BUY", 0.001, 45000.0, 45.0, environment="testnet")
    db.record_trade("ETHUSDC", "BUY", 0.1, 3000.0, 300.0, environment="testnet")
    db.record_trade("BTCUSDC", "SELL", 0.001, 46000.0, 46.0, environment="testnet")
    
    # Add live trades
    print("📝 Adding live trades...")
    db.record_trade("SOLUSDC", "BUY", 1.0, 100.0, 100.0, environment="live")
    db.record_trade("AVAXUSDC", "BUY", 2.0, 50.0, 100.0, environment="live")
    db.record_trade("SOLUSDC", "SELL", 1.0, 110.0, 110.0, environment="live")
    
    # Test environment-specific queries
    print("\n🔍 Testing environment-specific queries...")
    
    # Get testnet trades
    testnet_trades = db.get_trades_by_environment("testnet")
    print(f"   Testnet trades: {len(testnet_trades)}")
    for trade in testnet_trades:
        print(f"     • {trade['symbol']} {trade['side']} at ${trade['price']}")
    
    # Get live trades
    live_trades = db.get_trades_by_environment("live")
    print(f"   Live trades: {len(live_trades)}")
    for trade in live_trades:
        print(f"     • {trade['symbol']} {trade['side']} at ${trade['price']}")
    
    # Test daily trade counts
    print("\n📊 Testing daily trade counts...")
    testnet_count = db.get_daily_trade_count(environment="testnet")
    live_count = db.get_daily_trade_count(environment="live")
    total_count = db.get_daily_trade_count()
    
    print(f"   Testnet trades today: {testnet_count}")
    print(f"   Live trades today: {live_count}")
    print(f"   Total trades today: {total_count}")
    
    # Test environment stats
    print("\n📈 Testing environment statistics...")
    stats = db.get_trade_environment_stats()
    print(f"   Environment stats: {stats}")
    
    # Verify separation
    print("\n✅ Verification:")
    if len(testnet_trades) == 3 and len(live_trades) == 3:
        print("   ✓ Trade counts are correct")
    else:
        print("   ✗ Trade counts are incorrect")
    
    if testnet_count == 3 and live_count == 3 and total_count == 6:
        print("   ✓ Daily counts are correct")
    else:
        print("   ✗ Daily counts are incorrect")
    
    if "testnet" in stats and "live" in stats and stats["testnet"] == 3 and stats["live"] == 3:
        print("   ✓ Environment stats are correct")
    else:
        print("   ✗ Environment stats are incorrect")
    
    print("\n🎉 Environment separation test completed!")


if __name__ == "__main__":
    test_environment_separation() 