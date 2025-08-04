#!/usr/bin/env python3
"""
Telegram Setup Helper
Quick setup for Telegram notifications
"""

import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def setup_telegram():
    """Interactive setup for Telegram notifications"""
    print("📱 Telegram Bot Setup")
    print("=" * 50)
    print()
    
    # Check if .env exists
    env_file = Path(".env")
    env_content = ""
    
    if env_file.exists():
        env_content = env_file.read_text()
        print("✅ Found existing .env file")
    else:
        print("📝 Creating new .env file")
    
    print()
    print("🤖 To set up Telegram notifications, you need:")
    print("1. Create a Telegram bot with @BotFather")
    print("2. Get your bot token")
    print("3. Get your chat ID")
    print()
    print("📋 Quick Guide:")
    print("1. Message @BotFather on Telegram")
    print("2. Send: /newbot")
    print("3. Follow instructions to get TOKEN")
    print("4. Message @userinfobot to get your CHAT_ID")
    print()
    
    # Get bot token
    current_token = ""
    if "TELEGRAM_BOT_TOKEN=" in env_content:
        try:
            current_token = env_content.split("TELEGRAM_BOT_TOKEN=")[1].split("\n")[0].strip()
            if current_token and not current_token.startswith("#"):
                print(f"🔍 Current bot token: {current_token[:10]}...{current_token[-10:]}")
        except:
            pass
    
    bot_token = input("🤖 Enter your Telegram bot token (or press Enter to keep current): ").strip()
    if not bot_token and current_token:
        bot_token = current_token
        print(f"   Using current token: {bot_token[:10]}...{bot_token[-10:]}")
    elif not bot_token:
        print("❌ No bot token provided. Skipping Telegram setup.")
        return False
    
    # Get chat ID
    current_chat_id = ""
    if "TELEGRAM_CHAT_ID=" in env_content:
        try:
            current_chat_id = env_content.split("TELEGRAM_CHAT_ID=")[1].split("\n")[0].strip()
            if current_chat_id and not current_chat_id.startswith("#"):
                print(f"🔍 Current chat ID: {current_chat_id}")
        except:
            pass
    
    chat_id = input("💬 Enter your Telegram chat ID (or press Enter to keep current): ").strip()
    if not chat_id and current_chat_id:
        chat_id = current_chat_id
        print(f"   Using current chat ID: {chat_id}")
    elif not chat_id:
        print("❌ No chat ID provided. Skipping Telegram setup.")
        return False
    
    # Update .env file
    lines = env_content.split("\n") if env_content else []
    
    # Remove existing telegram lines
    lines = [line for line in lines if not line.startswith("TELEGRAM_BOT_TOKEN=") and not line.startswith("TELEGRAM_CHAT_ID=")]
    
    # Add new telegram config
    lines.extend([
        "",
        "# Telegram Configuration",
        f"TELEGRAM_BOT_TOKEN={bot_token}",
        f"TELEGRAM_CHAT_ID={chat_id}",
        ""
    ])
    
    # Write updated .env
    env_file.write_text("\n".join(lines))
    
    print()
    print("✅ Telegram configuration saved to .env file!")
    print()
    
    # Test the configuration
    test_response = input("🧪 Test Telegram connection now? (y/n): ").lower()
    if test_response == 'y':
        test_telegram(bot_token, chat_id)
    
    return True


def test_telegram(bot_token, chat_id):
    """Test Telegram configuration"""
    try:
        from snipper_bot.utils.telegram import TelegramNotifier
        import asyncio
        
        print("🧪 Testing Telegram connection...")
        
        async def run_test():
            notifier = TelegramNotifier(bot_token, chat_id)
            
            # Test connection
            if await notifier.test_connection():
                print("✅ Connection successful!")
                
                # Send test message
                if await notifier.send_message("🎉 Snipper Bot Telegram notifications are working!"):
                    print("✅ Test message sent successfully!")
                    print("📱 Check your Telegram for the test message!")
                    return True
                else:
                    print("❌ Failed to send test message")
                    return False
            else:
                print("❌ Connection failed")
                print("💡 Check your bot token and chat ID")
                return False
        
        success = asyncio.run(run_test())
        
        if success:
            print()
            print("🎉 Telegram setup complete!")
            print("💡 Now you can run: python web_server.py --testnet --notifications")
        else:
            print()
            print("❌ Telegram test failed. Please check your configuration.")
        
    except Exception as e:
        print(f"❌ Error testing Telegram: {e}")
        print("💡 Make sure you have installed the requirements: pip install -r requirements.txt")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="🤖 Snipper Bot - Telegram Setup Helper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/setup_telegram.py          # Interactive setup
  python scripts/setup_telegram.py --help   # Show this help
  
Note: If Telegram is already working in your bot, you don't need this script!
        """
    )
    parser.add_argument('--check', action='store_true', 
                       help='Check current Telegram configuration without changing it')
    
    args = parser.parse_args()
    
    if args.check:
        # Just check configuration
        env_file = Path(".env")
        if env_file.exists():
            env_content = env_file.read_text()
            if "TELEGRAM_BOT_TOKEN=" in env_content and "TELEGRAM_CHAT_ID=" in env_content:
                print("✅ Telegram is already configured!")
                print("🚀 Use: python scripts/web_server.py --testnet --notifications")
                return
        print("❌ Telegram not configured. Run without --check to set up.")
        return
    
    print("🤖 Snipper Bot - Telegram Setup")
    print("=" * 50)
    print()
    
    if setup_telegram():
        print()
        print("🚀 Ready to use Telegram notifications!")
        print()
        print("📋 Next steps:")
        print("1. Run: python scripts/web_server.py --testnet --notifications")
        print("2. Or: python main.py --testnet --notifications")
        print("3. Your bot will send updates to Telegram!")


if __name__ == "__main__":
    main()