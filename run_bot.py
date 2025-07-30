#!/usr/bin/env python3
"""
Simple wrapper script to run the trading bot with common configurations
"""

import subprocess
import sys
import os

def run_testnet():
    """Run bot in testnet mode"""
    print("🚀 Starting bot in TESTNET mode (Safe Testing)")
    print("This mode uses fake money for testing purposes.")
    print("-" * 50)
    
    cmd = [sys.executable, "main.py", "--testnet"]
    subprocess.run(cmd)

def run_live():
    """Run bot in live mode"""
    print("⚠️  WARNING: Starting bot in LIVE mode (Real Money)")
    print("This mode will trade with real money!")
    print("Make sure you have:")
    print("  - Sufficient USDC balance")
    print("  - Proper API permissions")
    print("  - Tested thoroughly on testnet first")
    print("-" * 50)
    
    confirm = input("Are you sure you want to continue? (yes/no): ")
    if confirm.lower() in ['yes', 'y']:
        cmd = [sys.executable, "main.py", "--live"]
        subprocess.run(cmd)
    else:
        print("Operation cancelled.")

def run_custom():
    """Run bot with custom parameters"""
    print("🔧 Custom Configuration Mode")
    print("Enter your parameters (press Enter to use defaults):")
    
    # Build command
    cmd = [sys.executable, "main.py"]
    
    # Mode selection
    mode = input("Mode (testnet/live): ").lower()
    if mode == "testnet":
        cmd.append("--testnet")
    elif mode == "live":
        cmd.append("--live")
    else:
        print("Invalid mode. Using testnet.")
        cmd.append("--testnet")
    
    # Trading parameters
    allocation = input("Allocation percentage (default 10): ")
    if allocation:
        cmd.extend(["--allocation", allocation])
    
    max_trades = input("Max trades per day (default 5): ")
    if max_trades:
        cmd.extend(["--max-trades", max_trades])
    
    profit_take = input("Take profit percentage (default 20): ")
    if profit_take:
        cmd.extend(["--profit-take", profit_take])
    
    stop_loss = input("Stop loss percentage (default 10): ")
    if stop_loss:
        cmd.extend(["--stop-loss", stop_loss])
    
    scan_interval = input("Scan interval in seconds (default 30): ")
    if scan_interval:
        cmd.extend(["--scan-interval", scan_interval])
    
    print(f"\nRunning command: {' '.join(cmd)}")
    subprocess.run(cmd)

def show_help():
    """Show help information"""
    print("""
🤖 Binance New Listing Trading Bot

Usage:
  python run_bot.py [option]

Options:
  1, testnet    - Run in testnet mode (safe testing)
  2, live       - Run in live mode (real money)
  3, custom     - Run with custom parameters
  h, help       - Show this help message

Examples:
  python run_bot.py testnet
  python run_bot.py live
  python run_bot.py custom

For advanced usage, run directly:
  python main.py --help
""")

def main():
    """Main function"""
    if len(sys.argv) > 1:
        option = sys.argv[1].lower()
    else:
        print("🤖 Binance New Listing Trading Bot")
        print("=" * 40)
        print("1. Testnet Mode (Safe Testing)")
        print("2. Live Mode (Real Money)")
        print("3. Custom Configuration")
        print("h. Help")
        print("-" * 40)
        option = input("Select option (1-3, h): ").lower()
    
    if option in ['1', 'testnet']:
        run_testnet()
    elif option in ['2', 'live']:
        run_live()
    elif option in ['3', 'custom']:
        run_custom()
    elif option in ['h', 'help']:
        show_help()
    else:
        print("Invalid option. Use 'python run_bot.py help' for usage information.")

if __name__ == "__main__":
    main() 