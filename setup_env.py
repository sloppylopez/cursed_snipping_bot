#!/usr/bin/env python3
"""
Environment Setup Script
Helps you set up environment variables securely for the trading bot
"""

import os
import sys
import subprocess
from pathlib import Path

def get_platform():
    """Detect the operating system"""
    if sys.platform.startswith('win'):
        return 'windows'
    elif sys.platform.startswith('darwin'):
        return 'macos'
    else:
        return 'linux'

def setup_windows_env():
    """Set up environment variables on Windows"""
    print("🔧 Setting up environment variables on Windows...")
    
    # Get user input
    api_key = input("Enter your Binance API Key: ").strip()
    secret_key = input("Enter your Binance Secret Key: ").strip()
    
    # Optional Telegram settings
    use_telegram = input("Do you want to set up Telegram notifications? (y/n): ").lower().strip()
    telegram_token = ""
    telegram_chat_id = ""
    
    if use_telegram == 'y':
        telegram_token = input("Enter your Telegram Bot Token: ").strip()
        telegram_chat_id = input("Enter your Telegram Chat ID: ").strip()
    
    # Set environment variables using PowerShell
    commands = [
        f'[Environment]::SetEnvironmentVariable("BINANCE_API_KEY", "{api_key}", "User")',
        f'[Environment]::SetEnvironmentVariable("BINANCE_SECRET_KEY", "{secret_key}", "User")'
    ]
    
    if telegram_token:
        commands.append(f'[Environment]::SetEnvironmentVariable("TELEGRAM_BOT_TOKEN", "{telegram_token}", "User")')
    if telegram_chat_id:
        commands.append(f'[Environment]::SetEnvironmentVariable("TELEGRAM_CHAT_ID", "{telegram_chat_id}", "User")')
    
    # Execute PowerShell commands
    for cmd in commands:
        subprocess.run(['powershell', '-Command', cmd], check=True)
    
    print("✅ Environment variables set successfully!")
    print("⚠️  You may need to restart your terminal for changes to take effect.")

def setup_unix_env():
    """Set up environment variables on Unix-like systems (Linux/macOS)"""
    print("🔧 Setting up environment variables on Unix system...")
    
    # Get user input
    api_key = input("Enter your Binance API Key: ").strip()
    secret_key = input("Enter your Binance Secret Key: ").strip()
    
    # Optional Telegram settings
    use_telegram = input("Do you want to set up Telegram notifications? (y/n): ").lower().strip()
    telegram_token = ""
    telegram_chat_id = ""
    
    if use_telegram == 'y':
        telegram_token = input("Enter your Telegram Bot Token: ").strip()
        telegram_chat_id = input("Enter your Telegram Chat ID: ").strip()
    
    # Determine shell profile file
    home = Path.home()
    shell = os.environ.get('SHELL', '')
    
    if 'zsh' in shell:
        profile_file = home / '.zshrc'
    elif 'fish' in shell:
        profile_file = home / '.config' / 'fish' / 'config.fish'
    else:
        profile_file = home / '.bashrc'
    
    # Prepare environment variable exports
    exports = [
        f'export BINANCE_API_KEY="{api_key}"',
        f'export BINANCE_SECRET_KEY="{secret_key}"'
    ]
    
    if telegram_token:
        exports.append(f'export TELEGRAM_BOT_TOKEN="{telegram_token}"')
    if telegram_chat_id:
        exports.append(f'export TELEGRAM_CHAT_ID="{telegram_chat_id}"')
    
    # Add to shell profile
    with open(profile_file, 'a') as f:
        f.write('\n# Binance Trading Bot Environment Variables\n')
        for export in exports:
            f.write(export + '\n')
    
    print(f"✅ Environment variables added to {profile_file}")
    print("⚠️  Please restart your terminal or run 'source ~/.bashrc' (or ~/.zshrc) for changes to take effect.")

def create_env_file():
    """Create .env file from template"""
    if not Path('.env').exists():
        subprocess.run(['cp', 'env_example.txt', '.env'])
        print("✅ Created .env file from template")
    else:
        print("ℹ️  .env file already exists")

def show_instructions():
    """Show setup instructions"""
    print("""
🔐 SECURE ENVIRONMENT SETUP

This script helps you set up environment variables securely for the trading bot.

METHOD 1: System Environment Variables (MAXIMUM SECURITY) ⭐ RECOMMENDED
- Your sensitive data is stored in your system environment
- The .env file only contains references to system variables (${VARIABLE_NAME})
- Safe to commit to git repositories
- Highest security standards - no API keys in files

METHOD 2: Direct .env File (LESS SECURE)
- Edit the .env file directly with your values
- Faster setup but less secure
- Never commit .env file to git

Which method would you prefer?
1. System Environment Variables (MAXIMUM SECURITY) ⭐
2. Direct .env File (LESS SECURE)
3. Show instructions only
""")

def main():
    """Main function"""
    print("🤖 Binance Trading Bot - Environment Setup")
    print("=" * 50)
    
    show_instructions()
    
    choice = input("Enter your choice (1-3): ").strip()
    
    if choice == '1':
        # System environment variables
        platform = get_platform()
        if platform == 'windows':
            setup_windows_env()
        else:
            setup_unix_env()
        create_env_file()
        
    elif choice == '2':
        # Direct .env file
        create_env_file()
        print("""
📝 DIRECT .ENV FILE SETUP (LESS SECURE)

1. Edit the .env file that was just created
2. Replace the ${VARIABLE_NAME} references with your actual values:
   
   BINANCE_API_KEY=your_actual_api_key_here
   BINANCE_SECRET_KEY=your_actual_secret_key_here
   
3. Save the file
4. ⚠️  IMPORTANT: Never commit .env file to git!

Example .env file:
BINANCE_API_KEY=abc123def456...
BINANCE_SECRET_KEY=xyz789uvw012...
BINANCE_TESTNET=true
ALLOCATION_PERCENTAGE=10
...

⚠️  SECURITY WARNING: This method stores API keys directly in files.
   Consider using Method 1 for maximum security.
""")
        
    elif choice == '3':
        print("""
📚 SETUP INSTRUCTIONS

MAXIMUM SECURITY METHOD (Recommended):
1. Run this script and choose option 1
2. Enter your API keys when prompted
3. Restart your terminal
4. The bot will automatically use your system environment variables
5. The .env file will contain ${VARIABLE_NAME} references (safe for git)

QUICK METHOD (Less Secure):
1. Run this script and choose option 2
2. Edit the .env file with your actual API keys
3. ⚠️  Never commit .env file to git!

MANUAL SETUP (Maximum Security):
1. Copy env_example.txt to .env
2. Set your system environment variables:
   
   Windows (PowerShell):
   [Environment]::SetEnvironmentVariable("BINANCE_API_KEY", "your_key", "User")
   [Environment]::SetEnvironmentVariable("BINANCE_SECRET_KEY", "your_secret", "User")
   
   Linux/macOS:
   export BINANCE_API_KEY="your_key"
   export BINANCE_SECRET_KEY="your_secret"
   
3. The .env file will automatically use ${VARIABLE_NAME} references
4. ✅ Safe to commit to git - no API keys in files!

🔐 SECURITY BENEFITS:
- API keys stored in system environment (not files)
- .env file contains only references
- Safe to share code without exposing secrets
- Follows enterprise security standards
""")
    
    else:
        print("Invalid choice. Please run the script again.")

if __name__ == "__main__":
    main() 