#!/usr/bin/env python3
"""
Test Database Recording
Verifies that trades are properly recorded to the database after consent approval
"""

import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.core.database import TradeDatabase
import sqlite3


def test_database_recording():
    """Test that trades are properly recorded to the database"""
    print("🧪 Testing Database Recording")
    print("=" * 50)
    
    config = OptimizedConfig()
    db = TradeDatabase(config.DATABASE_FILE)
    
    # Check current database state
    print("\n📊 Current Database State:")
    try:
        with sqlite3.connect(config.DATABASE_FILE) as conn:
            cursor = conn.cursor()
            
            # Check listings
            cursor.execute("SELECT COUNT(*) FROM new_listings")
            listings_count = cursor.fetchone()[0]
            print(f"   • Listings: {listings_count}")
            
            # Check trades
            cursor.execute("SELECT COUNT(*) FROM trades")
            trades_count = cursor.fetchone()[0]
            print(f"   • Trades: {trades_count}")
            
            if listings_count > 0:
                print("\n📋 Recent Listings:")
                cursor.execute("SELECT symbol, listing_time, initial_price FROM new_listings ORDER BY listing_time DESC LIMIT 5")
                for row in cursor.fetchall():
                    print(f"   • {row[0]} - {row[1]} - ${row[2]:.4f}")
            
            if trades_count > 0:
                print("\n💰 Recent Trades:")
                cursor.execute("SELECT symbol, side, price, quantity, timestamp FROM trades ORDER BY timestamp DESC LIMIT 5")
                for row in cursor.fetchall():
                    print(f"   • {row[0]} {row[1]} - ${row[2]:.4f} x {row[3]:.6f} - {row[4]}")
    
    except Exception as e:
        print(f"❌ Error checking database: {e}")
    
    print("\n💡 Next Steps:")
    print("   1. Start the bot with simulation: python main.py --testnet --simulate-new-listings --require-buy-consent")
    print("   2. Approve a trade via Telegram")
    print("   3. Check if the trade appears in Recent Trades and Recent Listings")
    print("   4. Run this script again to verify database updates")


if __name__ == "__main__":
    test_database_recording() 