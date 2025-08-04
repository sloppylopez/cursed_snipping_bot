#!/usr/bin/env python3
"""
Test script for consent mechanism with simulated new listings.
This script demonstrates how to test the consent feature without real new listings.
"""

import asyncio
import os
import sys
import time
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.core.bot import FastTradingBot
from snipper_bot.utils.logger import setup_logger

async def test_consent_simulation():
    """Test the consent mechanism with simulated new listings"""
    
    print("🎭 CONSENT MECHANISM SIMULATION TEST")
    print("=" * 50)
    
    # Set up environment for testing
    os.environ['BINANCE_TESTNET'] = 'true'
    os.environ['SIMULATE_NEW_LISTINGS'] = 'true'
    os.environ['REQUIRE_BUY_CONSENT'] = 'true'
    os.environ['REQUIRE_SELL_CONSENT'] = 'true'
    os.environ['CONSENT_TIMEOUT_SECONDS'] = '30'  # Shorter timeout for testing
    os.environ['SIMULATION_INTERVAL_SECONDS'] = '10'  # Faster simulation for testing
    
    # Create config
    config = OptimizedConfig()
    
    # Set up logging
    setup_logger(config)
    
    print(f"📊 Configuration:")
    print(f"   • Testnet: {config.BINANCE_TESTNET}")
    print(f"   • Simulate New Listings: {config.SIMULATE_NEW_LISTINGS}")
    print(f"   • Require Buy Consent: {config.REQUIRE_BUY_CONSENT}")
    print(f"   • Require Sell Consent: {config.REQUIRE_SELL_CONSENT}")
    print(f"   • Consent Timeout: {config.CONSENT_TIMEOUT_SECONDS} seconds")
    print(f"   • Simulation Interval: {config.SIMULATION_INTERVAL_SECONDS} seconds")
    print(f"   • Simulation Symbols: {', '.join(config.SIMULATION_SYMBOLS)}")
    print()
    
    if not config.SIMULATION_ENABLED:
        print("❌ ERROR: Simulation is not enabled!")
        print("   Make sure BINANCE_TESTNET=true and SIMULATE_NEW_LISTINGS=true")
        return
    
    print("🚀 Starting bot with consent simulation...")
    print("   • The bot will simulate new listings every 10 seconds")
    print("   • Each listing will trigger a consent request via Telegram")
    print("   • You can approve/reject via Telegram messages")
    print("   • Press Ctrl+C to stop the test")
    print()
    
    try:
        # Create and start the bot
        bot = FastTradingBot(config)
        await bot.initialize()
        
        print("✅ Bot initialized successfully!")
        print("📱 Check your Telegram for consent requests...")
        print("   Reply with: approve <consent_id> or reject <consent_id>")
        print()
        
        # Run the bot for a limited time
        start_time = time.time()
        max_runtime = 300  # 5 minutes
        
        while time.time() - start_time < max_runtime:
            try:
                # Scan for new listings (will trigger simulation)
                await bot.scan_for_new_listings()
                
                # Monitor positions
                await bot.monitor_positions()
                
                # Wait before next scan
                await asyncio.sleep(5)
                
            except KeyboardInterrupt:
                print("\n⏹️  Test interrupted by user")
                break
            except Exception as e:
                print(f"❌ Error during test: {e}")
                break
        
        print("\n🏁 Test completed!")
        
    except Exception as e:
        print(f"❌ Failed to start bot: {e}")
    
    finally:
        # Cleanup
        if 'bot' in locals():
            await bot.stop()

async def test_manual_consent():
    """Test consent mechanism manually without bot"""
    
    print("🎯 MANUAL CONSENT TEST")
    print("=" * 30)
    
    # Set up environment
    os.environ['BINANCE_TESTNET'] = 'true'
    os.environ['REQUIRE_BUY_CONSENT'] = 'true'
    os.environ['CONSENT_TIMEOUT_SECONDS'] = '30'
    
    config = OptimizedConfig()
    setup_logger(config)
    
    from snipper_bot.utils.telegram import TelegramNotifier, ConsentManager
    
    try:
        # Initialize Telegram notifier
        telegram = TelegramNotifier(config)
        consent_manager = ConsentManager(telegram)
        
        print("📱 Testing consent request...")
        print("   Check your Telegram for the consent message")
        print("   Reply with: approve <consent_id> or reject <consent_id>")
        print()
        
        # Request consent
        approved = await consent_manager.request_consent(
            action="BUY",
            symbol="TESTUSDC",
            price=1.50,
            quantity=100.0,
            reason="Manual Test",
            timeout_seconds=30
        )
        
        if approved:
            print("✅ Consent was APPROVED!")
        else:
            print("❌ Consent was REJECTED or timed out!")
            
    except Exception as e:
        print(f"❌ Error in manual test: {e}")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test consent mechanism with simulation")
    parser.add_argument("--manual", action="store_true", help="Run manual consent test only")
    parser.add_argument("--simulation", action="store_true", help="Run full simulation test")
    
    args = parser.parse_args()
    
    if args.manual:
        asyncio.run(test_manual_consent())
    elif args.simulation:
        asyncio.run(test_consent_simulation())
    else:
        print("🎭 CONSENT MECHANISM TESTING")
        print("=" * 30)
        print()
        print("Choose a test mode:")
        print("1. Manual consent test: python scripts/test_consent_simulation.py --manual")
        print("2. Full simulation test: python scripts/test_consent_simulation.py --simulation")
        print()
        print("Manual test: Tests consent request/response without bot")
        print("Simulation test: Runs full bot with simulated new listings")

if __name__ == "__main__":
    main() 