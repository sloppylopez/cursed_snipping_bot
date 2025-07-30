#!/usr/bin/env python3
"""
Test script for Telegram notifications
"""

import asyncio
import sys
import os
from pathlib import Path

# Change to project root directory to find .env file
project_root = Path(__file__).parent.parent
os.chdir(project_root)

# Add src to path for imports
sys.path.insert(0, str(project_root / "src"))

from snipper_bot import OptimizedConfig, TelegramNotifier


async def test_telegram():
    """Test Telegram notifications"""
    print("🧪 Testing Telegram Notifications")
    print("=" * 40)
    
    # Load config
    config = OptimizedConfig()
    
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        print("❌ Telegram credentials not found!")
        print("   Please add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to your .env file")
        return False
    
    print(f"📱 Bot Token: {config.TELEGRAM_BOT_TOKEN[:10]}...")
    print(f"💬 Chat ID: {config.TELEGRAM_CHAT_ID}")
    print(f"🔔 Notifications Enabled: {config.ENABLE_NOTIFICATIONS}")
    
    # Create notifier
    notifier = TelegramNotifier(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
    
    # Test connection
    print("\n🔗 Testing connection...")
    if await notifier.test_connection():
        print("✅ Connection successful!")
    else:
        print("❌ Connection failed!")
        return False
    
    # Test notifications
    print("\n📤 Testing notifications...")
    
    # Test basic message
    print("   📝 Sending test message...")
    if await notifier.send_message("🧪 Test message from Snipper Bot"):
        print("   ✅ Test message sent!")
    else:
        print("   ❌ Test message failed!")
    
    # Test new listing notification
    print("   🚀 Sending new listing notification...")
    if await notifier.send_new_listing_notification("TESTUSDC", 0.001234, 50000):
        print("   ✅ New listing notification sent!")
    else:
        print("   ❌ New listing notification failed!")
    
    # Test trade notification
    print("   🟢 Sending buy notification...")
    if await notifier.send_trade_notification("TESTUSDC", "BUY", 0.001234, 1000, "Test Trade"):
        print("   ✅ Buy notification sent!")
    else:
        print("   ❌ Buy notification failed!")
    
    # Test profit notification
    print("   💰 Sending profit notification...")
    if await notifier.send_profit_notification("TESTUSDC", 25.5, 12.75, "Take Profit"):
        print("   ✅ Profit notification sent!")
    else:
        print("   ❌ Profit notification failed!")
    
    print("\n🎉 All tests completed!")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_telegram())
    sys.exit(0 if success else 1) 