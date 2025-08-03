#!/usr/bin/env python3
"""
Debug test script to verify consent flow with detailed logging
"""

import asyncio
import sys
import os
sys.path.append('src')

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.utils.telegram import TelegramNotifier, ConsentManager

async def test_consent_debug():
    print("🧪 DEBUGGING CONSENT FLOW")
    print("=" * 50)
    
    # Create config with notifications enabled
    config = OptimizedConfig()
    config.ENABLE_NOTIFICATIONS = True
    config.REQUIRE_BUY_CONSENT = True
    config.REQUIRE_SELL_CONSENT = True
    config.CONSENT_TIMEOUT_SECONDS = 30
    
    print(f"ENABLE_NOTIFICATIONS: {config.ENABLE_NOTIFICATIONS}")
    print(f"TELEGRAM_BOT_TOKEN: {'SET' if config.TELEGRAM_BOT_TOKEN else 'NOT SET'}")
    print(f"TELEGRAM_CHAT_ID: {'SET' if config.TELEGRAM_CHAT_ID else 'NOT SET'}")
    
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        print("❌ Telegram credentials not set - cannot test consent flow")
        return
    
    # Initialize Telegram and Consent Manager
    telegram = TelegramNotifier(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
    consent_manager = ConsentManager(telegram)
    
    # Set up the consent manager reference
    telegram.set_consent_manager(consent_manager)
    
    print("📱 Testing Telegram connection...")
    connected = await telegram.test_connection()
    if not connected:
        print("❌ Telegram connection failed")
        return
    
    print("✅ Telegram connected successfully")
    
    # Test consent request
    print("\n🔄 Testing consent request...")
    print("You should receive a Telegram message with buttons in 30 seconds...")
    print("Click the APPROVE or REJECT button and watch for the response!")
    
    # Start polling task
    polling_task = asyncio.create_task(poll_telegram_updates(telegram))
    
    try:
        approved = await consent_manager.request_consent(
            action="BUY",
            symbol="TESTUSDC",
            price=1.2345,
            quantity=100.0,
            reason="Debug test consent flow",
            timeout_seconds=30
        )
        
        print(f"Consent result: {'APPROVED' if approved else 'REJECTED/TIMEOUT'}")
        
    except Exception as e:
        print(f"❌ Error during consent test: {e}")
    finally:
        # Cancel polling task
        polling_task.cancel()
        try:
            await polling_task
        except asyncio.CancelledError:
            pass

async def poll_telegram_updates(telegram):
    """Poll for Telegram updates"""
    print("📡 Starting Telegram polling...")
    try:
        while True:
            try:
                updates = await telegram.get_updates(timeout=1)
                for update in updates:
                    await telegram.handle_incoming_message(update)
            except Exception as e:
                # Ignore polling errors
                pass
            await asyncio.sleep(0.1)  # Small delay between polls
    except asyncio.CancelledError:
        print("📡 Stopping Telegram polling...")

if __name__ == "__main__":
    asyncio.run(test_consent_debug()) 