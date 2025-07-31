#!/usr/bin/env python3
"""
Quick Database Check
Shows what's currently in the trading database
"""

import sys
import os
import sqlite3
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig


def check_database():
    """Check database contents"""
    config = OptimizedConfig()
    db_file = config.DATABASE_FILE
    
    if not os.path.exists(db_file):
        print("❌ No database file found")
        return
    
    print(f"📊 Checking database: {db_file}")
    print("=" * 50)
    
    try:
        with sqlite3.connect(db_file) as conn:
            cursor = conn.cursor()
            
            # Check new listings
            print("\n📋 NEW LISTINGS:")
            cursor.execute("SELECT symbol, base_asset, quote_asset, initial_price FROM new_listings")
            listings = cursor.fetchall()
            
            if listings:
                for symbol, base, quote, price in listings:
                    print(f"  • {symbol} ({base}/{quote}) - ${price}")
            else:
                print("  (none)")
            
            # Check trades
            print("\n💼 RECENT TRADES:")
            cursor.execute("""
                SELECT symbol, side, quantity, price, status, timestamp 
                FROM trades 
                ORDER BY timestamp DESC 
                LIMIT 5
            """)
            trades = cursor.fetchall()
            
            if trades:
                for symbol, side, qty, price, status, timestamp in trades:
                    print(f"  • {side} {qty} {symbol} @ ${price} ({status}) - {timestamp}")
            else:
                print("  (none)")
            
            # Count totals
            cursor.execute("SELECT COUNT(*) FROM new_listings")
            listing_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM trades")
            trade_count = cursor.fetchone()[0]
            
            print(f"\n📊 TOTALS:")
            print(f"  • {listing_count} listings")
            print(f"  • {trade_count} trades")
            
            # Check for any fake pairs
            cursor.execute("SELECT DISTINCT symbol FROM new_listings UNION SELECT DISTINCT symbol FROM trades")
            all_symbols = [row[0] for row in cursor.fetchall()]
            
            fake_patterns = ['DEMO', 'TEST', 'FAKE', 'SAMPLE']
            fake_symbols = [s for s in all_symbols if any(pattern in s.upper() for pattern in fake_patterns)]
            
            if fake_symbols:
                print(f"\n❌ FAKE PAIRS DETECTED: {', '.join(fake_symbols)}")
                print("   Run: python fix_fake_pairs.py")
            else:
                print(f"\n✅ ALL PAIRS ARE REAL: {', '.join(all_symbols)}")
            
    except Exception as e:
        print(f"❌ Error checking database: {e}")


if __name__ == "__main__":
    check_database()