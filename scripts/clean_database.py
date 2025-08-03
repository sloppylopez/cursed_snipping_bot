#!/usr/bin/env python3
"""
Clean Database Script
Removes all data from the trading database with configurable verbosity
"""

import sys
import os
import argparse
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
import sqlite3


def clean_database(verbose=False, auto_confirm=False):
    """Remove all data from the database"""
    print("🧹 Cleaning database...")
    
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
            
            # Show detailed data if verbose mode
            if verbose:
                print("\n  📋 Current listings:")
                cursor.execute("SELECT symbol, listing_time, initial_price FROM new_listings ORDER BY listing_time DESC")
                listings = cursor.fetchall()
                for listing in listings:
                    print(f"    • {listing[0]} - {listing[1]} - ${listing[2]:.4f}")
                
                print("\n  💰 Current trades:")
                cursor.execute("SELECT symbol, side, price, quantity, timestamp FROM trades ORDER BY timestamp DESC")
                trades = cursor.fetchall()
                for trade in trades:
                    print(f"    • {trade[0]} {trade[1]} - ${trade[2]:.4f} x {trade[3]:.6f} - {trade[4]}")
            else:
                # Show just symbols
                cursor.execute("SELECT symbol FROM new_listings")
                symbols = [row[0] for row in cursor.fetchall()]
                if symbols:
                    print(f"    Removing symbols: {', '.join(symbols)}")
            
            # Ask for confirmation (unless auto-confirm is enabled)
            if not auto_confirm:
                print(f"\n  ⚠️  This will remove ALL data from the database.")
                response = input(f"  Are you sure you want to proceed? (yes/no): ")
                if response.lower() != 'yes':
                    print("  ❌ Cleanup cancelled")
                    return
            else:
                print(f"  ⚠️  Auto-confirm enabled - proceeding with cleanup...")
            
            # Delete all data
            cursor.execute("DELETE FROM trades")
            cursor.execute("DELETE FROM new_listings") 
            cursor.execute("DELETE FROM daily_trades")
            
            # Reset auto-increment counters
            cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('trades', 'new_listings', 'daily_trades')")
            
            conn.commit()
            
            print("  ✅ All data removed successfully!")
            print("  🔄 Database is now clean and ready for real trading data")
            
    except Exception as e:
        print(f"  ❌ Error cleaning database: {e}")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Clean trading database")
    parser.add_argument("-v", "--verbose", action="store_true", 
                       help="Show detailed information about data being removed")
    parser.add_argument("--auto-confirm", action="store_true",
                       help="Skip confirmation prompt (for automated use)")
    args = parser.parse_args()
    
    print("🤖 Snipper Bot - Database Cleanup")
    print("=" * 50)
    print()
    
    clean_database(verbose=args.verbose, auto_confirm=args.auto_confirm)
    
    print()
    print("💡 You can now:")
    print("  • Run the bot normally without data interference")
    print("  • Only real listings from Binance will appear in Recent Listings")
    print("  • Use python scripts/add_demo_data_to_db.py to add demo data if needed")
    print("  • Start trading with a clean database")


if __name__ == "__main__":
    main() 