#!/usr/bin/env python3
"""
Test Clean Database Functionality
Demonstrates how to use the new clean database feature
"""

import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.core.database import TradeDatabase
from snipper_bot.web.api import SnipperBotAPI
import asyncio


def test_database_cleaning():
    """Test the database cleaning functionality"""
    print("🧪 Testing Database Cleaning Functionality")
    print("=" * 50)
    
    config = OptimizedConfig()
    db = TradeDatabase(config.DATABASE_FILE)
    
    # First, add some demo data to test with
    print("\n📊 Adding demo data for testing...")
    
    # Add some listings
    db.add_new_listing("TEST1", "TEST1", "USDT", 1.0, 1000.0, 1000000.0)
    db.add_new_listing("TEST2", "TEST2", "USDT", 2.0, 2000.0, 2000000.0)
    
    # Add some trades
    db.record_trade("TEST1", "BUY", 100.0, 1.0, 100.0, environment="testnet")
    db.record_trade("TEST2", "SELL", 50.0, 2.0, 100.0, environment="testnet")
    
    print("✅ Demo data added")
    
    # Test the clean_database method
    print("\n🧹 Testing database cleaning...")
    try:
        result = db.clean_database()
        print(f"✅ Database cleaned successfully!")
        print(f"   • Listings removed: {result['listings']}")
        print(f"   • Trades removed: {result['trades']}")
        print(f"   • Daily records removed: {result['daily_trades']}")
    except Exception as e:
        print(f"❌ Error cleaning database: {e}")
    
    # Verify the database is clean
    print("\n🔍 Verifying database is clean...")
    try:
        with db.db_file as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM new_listings")
            listings_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM trades")
            trades_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM daily_trades")
            daily_trades_count = cursor.fetchone()[0]
            
            if listings_count == 0 and trades_count == 0 and daily_trades_count == 0:
                print("✅ Database is completely clean!")
            else:
                print(f"⚠️  Database still has data: {listings_count} listings, {trades_count} trades, {daily_trades_count} daily records")
    except Exception as e:
        print(f"❌ Error verifying database: {e}")


async def test_api_clean_database():
    """Test the API clean database endpoint"""
    print("\n🌐 Testing API Clean Database Endpoint")
    print("=" * 50)
    
    # Create API instance
    api = SnipperBotAPI()
    
    # Add some demo data first
    config = OptimizedConfig()
    db = TradeDatabase(config.DATABASE_FILE)
    
    print("📊 Adding demo data for API test...")
    db.add_new_listing("API_TEST1", "API_TEST1", "USDT", 1.0, 1000.0, 1000000.0)
    db.record_trade("API_TEST1", "BUY", 100.0, 1.0, 100.0, environment="testnet")
    print("✅ Demo data added")
    
    # Test the API endpoint
    print("\n🧹 Testing API clean database endpoint...")
    try:
        # We need to create a test client to call the endpoint
        from fastapi.testclient import TestClient
        client = TestClient(api.app)
        
        response = client.post("/api/bot/clean-database")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ API clean database successful!")
            print(f"   • Message: {result['message']}")
            print(f"   • Listings removed: {result.get('listings_removed', 'N/A')}")
            print(f"   • Trades removed: {result.get('trades_removed', 'N/A')}")
        else:
            print(f"❌ API clean database failed: {response.status_code}")
            print(f"   • Response: {response.text}")
    except Exception as e:
        print(f"❌ Error testing API endpoint: {e}")


def main():
    """Main function"""
    print("🤖 Snipper Bot - Clean Database Testing")
    print("=" * 50)
    
    # Test the database class method
    test_database_cleaning()
    
    # Test the API endpoint
    try:
        asyncio.run(test_api_clean_database())
    except Exception as e:
        print(f"❌ Error testing API: {e}")
    
    print("\n💡 Clean Database Features:")
    print("  • Database class method: db.clean_database()")
    print("  • API endpoint: POST /api/bot/clean-database")
    print("  • Bot startup option: clean_database: true in config")
    print("  • WebSocket notifications when database is cleaned")
    print()
    print("🚀 Ready for testing with clean database!")


if __name__ == "__main__":
    main() 