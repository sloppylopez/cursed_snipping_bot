#!/usr/bin/env python3
"""
Test script for consent functionality.

This script demonstrates how the consent system works.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.utils.telegram import TelegramNotifier, ConsentManager
from snipper_bot.configs.optimized_config import OptimizedConfig


async def test_consent():
    """Test the consent functionality"""
    print("🧪 Testing Consent System")
    print("=" * 50)
    
    # Create config
    config = OptimizedConfig()
    
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        print("❌ Telegram credentials not configured!")
        print("   Please set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in your .env file")
        return
    
    # Initialize Telegram and consent manager
    telegram = TelegramNotifier(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
    consent_manager = ConsentManager(telegram)
    
    # Test connection
    print("📱 Testing Telegram connection...")
    if not await telegram.test_connection():
        print("❌ Failed to connect to Telegram")
        return
    
    print("✅ Telegram connection successful!")
    
    # Test consent request
    print("\n🔄 Testing consent request...")
    print("   You should receive a consent request message on Telegram")
    print("   Reply with 'approve <consent_id>' or 'reject <consent_id>'")
    
    # Request consent for a test trade
    approved = await consent_manager.request_consent(
        action="BUY",
        symbol="TESTUSDC",
        price=0.001234,
        quantity=1000.0,
        reason="Test Consent",
        timeout_seconds=30
    )
    
    if approved:
        print("✅ Consent was APPROVED!")
    else:
        print("❌ Consent was REJECTED or TIMEOUT")
    
    print("\n🎉 Consent test completed!")


if __name__ == "__main__":
    asyncio.run(test_consent()) 