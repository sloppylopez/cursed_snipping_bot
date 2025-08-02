# Example Bot Output

## Normal Operation (No Consent)

```
🔍 SCANNING FOR NEW LISTINGS...
   📊 Exchange: Binance
   💰 Target Pairs: USDC pairs only
   🕐 Scan Time: 2024-01-15 14:30:25

🎯 NEW LISTING DETECTED: PEPEUSDC
   📊 Exchange: Binance
   💰 Trading Pair: PEPEUSDC
   🕐 Detection Time: 2024-01-15 14:30:25
   📝 Added to database with ID: 123
   🚀 PROCEEDING WITH TRADE EXECUTION...
   ✅ BUY ORDER EXECUTED: PEPEUSDC
      💰 Quantity: 1000000.000000
      💵 Price: $0.000001
      💸 Total: $1.00 USDC
   ✅ TRADE SUCCESSFUL: PEPEUSDC position opened
   🎯 Strategy: Pump & Dump - New listing momentum
   📈 Expected: 15-30% price increase within hours
   🕐 Monitoring: Position will be tracked for profit/loss targets
```

## With Consent Enabled

```
🔍 SCANNING FOR NEW LISTINGS...
   📊 Exchange: Binance
   💰 Target Pairs: USDC pairs only
   🕐 Scan Time: 2024-01-15 14:30:25

🎯 NEW LISTING DETECTED: PEPEUSDC
   📊 Exchange: Binance
   💰 Trading Pair: PEPEUSDC
   🕐 Detection Time: 2024-01-15 14:30:25
   📝 Added to database with ID: 123
   🔄 Requesting consent for BUY PEPEUSDC
   📱 Consent request sent for BUY PEPEUSDC (ID: a1b2c3d4)
   
   [User receives Telegram message with consent request]
   
   ✅ Consent APPROVED for BUY PEPEUSDC
   🚀 PROCEEDING WITH TRADE EXECUTION...
   ✅ BUY ORDER EXECUTED: PEPEUSDC
      💰 Quantity: 1000000.000000
      💵 Price: $0.000001
      💸 Total: $1.00 USDC
   ✅ TRADE SUCCESSFUL: PEPEUSDC position opened
```

## Consent Rejected Example

```
🎯 NEW LISTING DETECTED: DOGEUSDC
   📊 Exchange: Binance
   💰 Trading Pair: DOGEUSDC
   🕐 Detection Time: 2024-01-15 14:35:10
   📝 Added to database with ID: 124
   🔄 Requesting consent for BUY DOGEUSDC
   📱 Consent request sent for BUY DOGEUSDC (ID: e5f6g7h8)
   
   [User receives Telegram message and replies: "reject e5f6g7h8"]
   
   ❌ Consent REJECTED for BUY DOGEUSDC - skipping trade
```

## Sell Consent Example

```
📈 NEW PEAK: PEPEUSDC at $0.000002
   🎯 PARTIAL PROFIT: PEPEUSDC +100% ($1.00)
   🔄 Requesting consent for SELL PEPEUSDC
   📱 Consent request sent for SELL PEPEUSDC (ID: i9j0k1l2)
   
   [User receives Telegram message and replies: "approve i9j0k1l2"]
   
   ✅ Consent APPROVED for SELL PEPEUSDC
   🎉 PROFIT TAKEN: PEPEUSDC +100.00% ($1.00)
```

## Telegram Consent Message Format

```
🔄 TRADE CONSENT REQUEST

🟢 Action: BUY
📈 Symbol: PEPEUSDC
💰 Price: $0.000001
📊 Quantity: 1000000.000000
💸 Total: $1.00
🎯 Reason: New Listing

⏰ Timeout: 60 seconds
🆔 ID: a1b2c3d4

Reply with:
✅ approve a1b2c3d4 - to approve
❌ reject a1b2c3d4 - to reject
```

## Configuration Examples

### Environment Variables (.env)
```env
# Enable consent for all trades
REQUIRE_BUY_CONSENT=true
REQUIRE_SELL_CONSENT=true
CONSENT_TIMEOUT_SECONDS=60

# Telegram setup (required for consent)
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
ENABLE_NOTIFICATIONS=true
```

### Command Line
```bash
# Enable consent for buy trades only
python main.py --testnet --require-buy-consent

# Enable consent for sell trades only  
python main.py --testnet --require-sell-consent

# Enable consent for all trades with 30-second timeout
python main.py --testnet --require-buy-consent --require-sell-consent --consent-timeout 30

# Test consent functionality
python scripts/test_consent.py
``` 