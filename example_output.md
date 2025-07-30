# Example Bot Output

Here's exactly what you'll see in the console when the bot runs:

## 🚀 Bot Startup
```
🤖 === BOT STATUS (TESTNET) ===
   💰 USDC Balance: $1000.00
   📊 Daily Trades: 0/5
   📈 Active Positions: 0
   🎯 Take Profit Target: 20%
   🛑 Stop Loss Level: 10%
   💸 Position Size: 10% of balance
   ⏳ No active positions - waiting for new listings...
   🔍 Scanning every 30 seconds
   📈 Monitoring positions every 30 seconds
```

## 🔍 Scanning for New Listings
```
🔍 SCANNING FOR NEW LISTINGS...
   📊 Exchange: Binance
   💰 Target Pairs: USDC pairs only
   🕐 Scan Time: 2024-01-15 14:30:00
   ⏳ No new listings found - continuing to monitor...
```

## 🎯 New Listing Detected
```
🎯 NEW LISTING DETECTED: BTCUSDC
   📊 Exchange: Binance
   💰 Trading Pair: BTCUSDC
   🕐 Detection Time: 2024-01-15 14:35:30

🔍 ANALYZING NEW LISTING: BTCUSDC
   📊 Exchange: Binance
   💰 Trading Pair: BTCUSDC
   💵 Current Price: $0.000123
   📈 24h Volume: $150,000.00
   ✅ APPROVED: BTCUSDC passed all evaluation criteria!
   🎯 TRADE OPPORTUNITY: New listing detected on Binance
   📊 Expected Strategy: Pump & Dump pattern typical for new listings
   🚀 Expected Movement: 20-50% price increase within first few hours

   📝 Added to database with ID: 1
   🚀 PROCEEDING WITH TRADE EXECUTION...
```

## 🚀 Buy Order Execution
```
🚀 EXECUTING BUY ORDER: BTCUSDC
   💰 Position Size: 8130.081300 BTCUSDC
   💵 Entry Price: $0.000123
   💸 Total Cost: $100.00 USDC
   🎯 Take Profit Target: 20%
   🛑 Stop Loss Level: 10%
   📈 Placing market BUY order...
   ✅ SUCCESS: BUY ORDER EXECUTED!
   📊 Order ID: 12345678
   💰 Quantity: 8130.081300 BTCUSDC
   💵 Price: $0.000123
   💸 Total Cost: $100.00 USDC
   🎯 Target Profit: $20.00
   🛑 Stop Loss: $10.00
   📈 Position opened and being monitored...

   ✅ TRADE SUCCESSFUL: BTCUSDC position opened
   🎯 Strategy: Pump & Dump - New listing momentum
   📈 Expected: 20-50% price increase within hours
   🕐 Monitoring: Position will be tracked for profit/loss targets
```

## 📊 Position Monitoring
```
📊 POSITION UPDATE: BTCUSDC
   💵 Entry Price: $0.000123
   📈 Current Price: $0.000135
   📊 P&L: +9.76% ($9.76)
   🎯 Target: 20% | 🛑 Stop: 10%
```

## 🎯 Take Profit Triggered
```
🎯 TAKE PROFIT TRIGGERED: BTCUSDC
   📈 Current P&L: 20.33% ($20.33)
   🎯 Target Achieved: 20%
   💰 Executing SELL order for profit...

💰 EXECUTING SELL ORDER: BTCUSDC
   📊 Reason: TAKE_PROFIT
   💰 Quantity: 8130.081300 BTCUSDC
   💵 Entry Price: $0.000123
   📈 Current Price: $0.000148
   📉 Placing market SELL order...
   🎉 PROFIT TAKEN: BTCUSDC
   📊 Order ID: 12345679
   💰 Quantity Sold: 8130.081300 BTCUSDC
   💵 Sell Price: $0.000148
   💸 Total Received: $120.33 USDC
   📈 Profit: $20.33 USDC (20.33%)
   🎯 Target Achievement: 101.7% of target
   🚀 SUCCESS: Pump & Dump strategy executed successfully!
```

## 🤖 Updated Bot Status
```
🤖 === BOT STATUS (TESTNET) ===
   💰 USDC Balance: $1120.33
   📊 Daily Trades: 1/5
   📈 Active Positions: 0
   🎯 Take Profit Target: 20%
   🛑 Stop Loss Level: 10%
   💸 Position Size: 10% of balance
   ⏳ No active positions - waiting for new listings...
   🔍 Scanning every 30 seconds
   📈 Monitoring positions every 30 seconds
```

## 🛑 Stop Loss Example
```
🛑 STOP LOSS TRIGGERED: BTCUSDC
   📉 Current P&L: -10.57% (-$10.57)
   🛑 Stop Loss Hit: 10%
   💰 Executing SELL order to limit losses...

💰 EXECUTING SELL ORDER: BTCUSDC
   📊 Reason: STOP_LOSS
   💰 Quantity: 8130.081300 BTCUSDC
   💵 Entry Price: $0.000123
   📈 Current Price: $0.000110
   📉 Placing market SELL order...
   🛑 STOP LOSS EXECUTED: BTCUSDC
   📊 Order ID: 12345680
   💰 Quantity Sold: 8130.081300 BTCUSDC
   💵 Sell Price: $0.000110
   💸 Total Received: $89.43 USDC
   📉 Loss: $10.57 USDC (-10.57%)
   🛡️ Risk Management: Losses limited as planned
```

## ❌ Rejected Listings
```
🔍 ANALYZING NEW LISTING: LOWVOLUSDC
   📊 Exchange: Binance
   💰 Trading Pair: LOWVOLUSDC
   💵 Current Price: $0.000001
   📈 24h Volume: $50,000.00
   ❌ REJECTED: Volume too low - $50,000.00 < $100,000.00 minimum

🔍 ANALYZING NEW LISTING: ALREADYTRADEDUSDC
   📊 Exchange: Binance
   💰 Trading Pair: ALREADYTRADEDUSDC
   ❌ REJECTED: Already traded ALREADYTRADEDUSDC today - skipping duplicate
```

This enhanced output provides:
- ✅ **Clear visual indicators** with emojis
- ✅ **Detailed trade analysis** with specific reasons
- ✅ **Real-time P&L tracking** in both percentage and dollar amounts
- ✅ **Strategy explanations** for each decision
- ✅ **Professional formatting** that's easy to read
- ✅ **Comprehensive status updates** every 5 minutes 