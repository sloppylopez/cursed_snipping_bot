#!/usr/bin/env python3
"""
Clean Demo Data Script
Removes demo/test data from the trading database
"""

import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.core.database import TradeDatabase
import sqlite3


def clean_demo_data():
    """Remove demo data from the database"""
    print("🧹 Cleaning demo data from trading database...")
    
    config = OptimizedConfig()
    db_file = config.DATABASE_FILE
    
    if not os.path.exists(db_file):
        print(f"  ℹ️  Database file {db_file} doesn't exist - nothing to clean")
        return
    
    try:
        with sqlite3.connect(db_file) as conn:
            cursor = conn.cursor()
            
            # Get count of existing records
            cursor.execute("SELECT COUNT(*) FROM new_listings")
            listings_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM trades")
            trades_count = cursor.fetchone()[0]
            
            print(f"  📊 Found {listings_count} listings and {trades_count} trades")
            
            if listings_count == 0 and trades_count == 0:
                print("  ✅ Database is already clean")
                return
            
            # Ask for confirmation
            response = input(f"  ⚠️  Delete all {listings_count} listings and {trades_count} trades? (yes/no): ")
            if response.lower() != 'yes':
                print("  ❌ Cleanup cancelled")
                return
            
            # Show what we're deleting
            cursor.execute("SELECT symbol FROM new_listings")
            symbols = [row[0] for row in cursor.fetchall()]
            if symbols:
                print(f"    Removing symbols: {', '.join(symbols)}")
            
            # Delete all data
            cursor.execute("DELETE FROM trades")
            cursor.execute("DELETE FROM new_listings") 
            cursor.execute("DELETE FROM daily_trades")
            
            # Reset auto-increment counters
            cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('trades', 'new_listings', 'daily_trades')")
            
            conn.commit()
            
            print("  ✅ All demo data removed successfully!")
            print("  🔄 Database is now clean and ready for real trading data")
            
    except Exception as e:
        print(f"  ❌ Error cleaning database: {e}")


def main():
    """Main function"""
    print("🤖 Snipper Bot - Demo Data Cleanup")
    print("=" * 50)
    print()
    
    clean_demo_data()
    
    print()
    print("💡 You can now:")
    print("  • Run the bot normally without demo data interference")
    print("  • Use python scripts/add_demo_data_to_db.py to add demo data if needed")
    print("  • Start trading with a clean database")


if __name__ == "__main__":
    main()