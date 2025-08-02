"""
Telegram notification service for the Snipper Bot.

This module provides functionality to send notifications via Telegram.
"""

import asyncio
import aiohttp
import time
from typing import Optional, Dict, Any
from loguru import logger


class ConsentManager:
    """Manages trade consent requests and responses."""
    
    def __init__(self, telegram_notifier):
        self.telegram = telegram_notifier
        self.pending_consents = {}  # {consent_id: asyncio.Event}
        self.consent_results = {}   # {consent_id: {'approved': bool, 'reason': str}}
    
    async def request_consent(self, action: str, symbol: str, price: float, 
                            quantity: float, reason: str = "", timeout_seconds: int = 60) -> bool:
        """
        Request user consent and wait for response.
        
        Args:
            action: Trade action (BUY/SELL)
            symbol: Trading symbol
            price: Trade price
            quantity: Trade quantity
            reason: Reason for the trade
            timeout_seconds: Timeout in seconds
            
        Returns:
            True if approved, False if rejected or timeout
        """
        if not self.telegram.enabled:
            logger.warning("📱 Telegram not enabled - skipping consent request")
            return True  # Auto-approve if Telegram not available
        
        # Request consent via Telegram
        consent_id = await self.telegram.request_consent(action, symbol, price, quantity, reason)
        if not consent_id:
            logger.error("📱 Failed to send consent request")
            return False
        
        # Create event for this consent
        consent_event = asyncio.Event()
        self.pending_consents[consent_id] = consent_event
        
        try:
            # Active polling for response with timeout
            start_time = time.time()
            logger.info(f"📱 Starting active polling for consent {consent_id} (timeout: {timeout_seconds}s)")
            
            while time.time() - start_time < timeout_seconds:
                # Check if consent event was set
                if consent_event.is_set():
                    logger.info(f"📱 Consent event was set for {consent_id}")
                    break
                
                # Actively poll for Telegram updates
                try:
                    updates = await self.telegram.get_updates(timeout=1)
                    if updates:
                        logger.info(f"📱 Received {len(updates)} updates during consent polling")
                        for update in updates:
                            await self.telegram.handle_incoming_message(update)
                except Exception as e:
                    # Ignore polling errors during consent wait
                    logger.debug(f"📱 Polling error during consent wait: {e}")
                
                # Small delay to avoid excessive polling
                await asyncio.sleep(0.5)
            
            # Check if we got a response
            if consent_event.is_set():
                # Get result
                result = self.consent_results.get(consent_id, {'approved': False, 'reason': 'No response'})
                approved = result['approved']
                reason = result.get('reason', '')
                
                # Send response notification
                logger.info(f"📱 About to send consent response notification for {action} {symbol}")
                await self.telegram.send_consent_response(consent_id, approved, reason)
                
                if approved:
                    logger.info(f"📱 Consent APPROVED for {action} {symbol}")
                else:
                    logger.info(f"📱 Consent REJECTED for {action} {symbol}: {reason}")
                
                return approved
            else:
                # Timeout occurred
                logger.warning(f"📱 Consent request TIMEOUT for {action} {symbol}")
                await self.telegram.send_consent_response(consent_id, False, "Timeout")
                return False
        finally:
            # Cleanup
            if consent_id in self.pending_consents:
                del self.pending_consents[consent_id]
            if consent_id in self.consent_results:
                del self.consent_results[consent_id]
            self.telegram.remove_pending_consent(consent_id)
    
    def handle_consent_response(self, consent_id: str, approved: bool, reason: str = ""):
        """
        Handle consent response from user.
        
        Args:
            consent_id: Consent ID
            approved: Whether consent was approved
            reason: Reason for rejection (if applicable)
        """
        logger.info(f"📱 ConsentManager.handle_consent_response called: {consent_id} (approved={approved}, reason='{reason}')")
        
        if consent_id in self.pending_consents:
            logger.info(f"📱 Setting consent result for {consent_id}: approved={approved}")
            self.consent_results[consent_id] = {
                'approved': approved,
                'reason': reason
            }
            logger.info(f"📱 Triggering consent event for {consent_id}")
            self.pending_consents[consent_id].set()
        else:
            logger.warning(f"📱 Received response for unknown consent ID: {consent_id}")
    
    def cleanup_expired_consents(self, timeout_seconds: int = 60):
        """Clean up expired consent requests."""
        self.telegram.cleanup_expired_consents(timeout_seconds)


class TelegramNotifier:
    """Telegram notification service for sending messages."""
    
    def __init__(self, bot_token: str, chat_id: str):
        """
        Initialize Telegram notifier.
        
        Args:
            bot_token: Telegram bot token
            chat_id: Telegram chat ID to send messages to
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.enabled = bool(bot_token and chat_id)
        
        # Consent tracking
        self.pending_consents = {}  # {consent_id: {'action': str, 'symbol': str, 'price': float, 'quantity': float, 'reason': str, 'timestamp': float}}
        
        if self.enabled:
            logger.info(f"📱 Telegram notifications enabled for chat {chat_id}")
        else:
            logger.warning("📱 Telegram notifications disabled - missing token or chat ID")
    
    async def send_message(self, message: str, parse_mode: str = "HTML", reply_markup: dict = None) -> bool:
        """
        Send a message via Telegram.
        
        Args:
            message: Message to send
            parse_mode: Parse mode (HTML, Markdown, etc.)
            reply_markup: Inline keyboard markup (optional)
            
        Returns:
            True if message sent successfully, False otherwise
        """
        if not self.enabled:
            return False
            
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/sendMessage"
                data = {
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": parse_mode
                }
                
                if reply_markup:
                    data["reply_markup"] = reply_markup
                
                async with session.post(url, json=data, timeout=10) as response:
                    if response.status == 200:
                        return True
                    else:
                        logger.error(f"Telegram API error: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False
    
    async def send_notification(self, title: str, message: str, emoji: str = "📢") -> bool:
        """
        Send a formatted notification.
        
        Args:
            title: Notification title
            message: Notification message
            emoji: Emoji for the notification
            
        Returns:
            True if sent successfully, False otherwise
        """
        formatted_message = f"{emoji} <b>{title}</b>\n\n{message}"
        return await self.send_message(formatted_message)
    
    async def send_trade_notification(self, symbol: str, action: str, price: float, 
                                    quantity: float, reason: str = "") -> bool:
        """
        Send a trade notification.
        
        Args:
            symbol: Trading symbol
            action: Trade action (BUY/SELL)
            price: Trade price
            quantity: Trade quantity
            reason: Reason for the trade
            
        Returns:
            True if sent successfully, False otherwise
        """
        emoji = "🟢" if action == "BUY" else "🔴"
        action_text = "BUY" if action == "BUY" else "SELL"
        
        message = f"<b>{action_text} {symbol}</b>\n"
        message += f"💰 Price: ${price:.6f}\n"
        message += f"📊 Quantity: {quantity:.6f}\n"
        message += f"💵 Total: ${price * quantity:.2f}"
        
        if reason:
            message += f"\n🎯 Reason: {reason}"
            
        return await self.send_notification(f"Trade Executed", message, emoji)
    
    async def send_new_listing_notification(self, symbol: str, price: float, 
                                          volume_24h: float = None) -> bool:
        """
        Send a new listing notification.
        
        Args:
            symbol: New listing symbol
            price: Initial price
            volume_24h: 24h volume (optional)
            
        Returns:
            True if sent successfully, False otherwise
        """
        message = f"<b>New Listing: {symbol}</b>\n"
        message += f"💰 Initial Price: ${price:.6f}\n"
        
        if volume_24h:
            message += f"📈 24h Volume: ${volume_24h:,.0f}"
            
        return await self.send_notification("New Coin Listed!", message, "🚀")
    
    async def send_profit_notification(self, symbol: str, profit_pct: float, 
                                     profit_usdc: float, reason: str = "") -> bool:
        """
        Send a profit notification.
        
        Args:
            symbol: Trading symbol
            profit_pct: Profit percentage
            profit_usdc: Profit in USDC
            reason: Reason for profit (e.g., "Take Profit", "Partial Sale")
            
        Returns:
            True if sent successfully, False otherwise
        """
        emoji = "🎯" if "partial" in reason.lower() else "💰"
        
        message = f"<b>Profit: {symbol}</b>\n"
        message += f"📈 Profit: +{profit_pct:.2f}%\n"
        message += f"💵 Amount: ${profit_usdc:.2f}"
        
        if reason:
            message += f"\n🎯 Type: {reason}"
            
        return await self.send_notification("Profit Taken!", message, emoji)
    
    async def send_loss_notification(self, symbol: str, loss_pct: float, 
                                   loss_usdc: float, reason: str = "") -> bool:
        """
        Send a loss notification.
        
        Args:
            symbol: Trading symbol
            loss_pct: Loss percentage
            loss_usdc: Loss in USDC
            reason: Reason for loss (e.g., "Stop Loss", "Trailing Stop")
            
        Returns:
            True if sent successfully, False otherwise
        """
        message = f"<b>Loss: {symbol}</b>\n"
        message += f"📉 Loss: {loss_pct:.2f}%\n"
        message += f"💸 Amount: ${loss_usdc:.2f}"
        
        if reason:
            message += f"\n🛡️ Type: {reason}"
            
        return await self.send_notification("Position Closed", message, "🛑")
    
    async def send_status_notification(self, status_data: Dict[str, Any]) -> bool:
        """
        Send a bot status notification.
        
        Args:
            status_data: Dictionary containing status information
            
        Returns:
            True if sent successfully, False otherwise
        """
        message = f"<b>Bot Status Update</b>\n\n"
        
        if 'balance' in status_data:
            message += f"💰 Balance: ${status_data['balance']:.2f}\n"
        
        if 'daily_trades' in status_data:
            message += f"📊 Daily Trades: {status_data['daily_trades']}\n"
            
        if 'active_positions' in status_data:
            message += f"📈 Active Positions: {status_data['active_positions']}\n"
            
        if 'total_pnl' in status_data:
            pnl = status_data['total_pnl']
            emoji = "🟢" if pnl >= 0 else "🔴"
            message += f"{emoji} Total P&L: ${pnl:+.2f}\n"
            
        return await self.send_notification("Bot Status", message, "🤖")
    
    async def send_error_notification(self, error: str, context: str = "") -> bool:
        """
        Send an error notification.
        
        Args:
            error: Error message
            context: Additional context
            
        Returns:
            True if sent successfully, False otherwise
        """
        message = f"<b>Bot Error</b>\n\n"
        message += f"❌ Error: {error}\n"
        
        if context:
            message += f"📍 Context: {context}"
            
        return await self.send_notification("Bot Error", message, "🚨")
    
    async def test_connection(self) -> bool:
        """
        Test Telegram connection.
        
        Returns:
            True if connection successful, False otherwise
        """
        if not self.enabled:
            return False
            
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/getMe"
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('ok'):
                            bot_name = data['result']['first_name']
                            logger.info(f"📱 Telegram bot connected: {bot_name}")
                            return True
                    return False
        except Exception as e:
            logger.error(f"Telegram connection test failed: {e}")
            return False
    
    async def request_consent(self, action: str, symbol: str, price: float, 
                            quantity: float, reason: str = "") -> Optional[str]:
        """
        Request user consent for a trade action.
        
        Args:
            action: Trade action (BUY/SELL)
            symbol: Trading symbol
            price: Trade price
            quantity: Trade quantity
            reason: Reason for the trade
            
        Returns:
            Consent ID if request sent successfully, None otherwise
        """
        if not self.enabled:
            return None
            
        try:
            import time
            import uuid
            
            consent_id = str(uuid.uuid4())[:8]  # Short ID for easier handling
            
            # Store consent request
            self.pending_consents[consent_id] = {
                'action': action,
                'symbol': symbol,
                'price': price,
                'quantity': quantity,
                'reason': reason,
                'timestamp': time.time()
            }
            
            # Create consent message
            emoji = "🟢" if action == "BUY" else "🔴"
            action_text = "BUY" if action == "BUY" else "SELL"
            
            message = f"<b>🔄 TRADE CONSENT REQUEST</b>\n\n"
            message += f"{emoji} <b>Action:</b> {action_text}\n"
            message += f"📈 <b>Symbol:</b> {symbol}\n"
            message += f"💰 <b>Price:</b> ${price:.6f}\n"
            message += f"📊 <b>Quantity:</b> {quantity:.6f}\n"
            message += f"💸 <b>Total:</b> ${quantity * price:.2f}\n"
            
            if reason:
                message += f"🎯 <b>Reason:</b> {reason}\n"
            
            message += f"\n⏰ <b>Timeout:</b> 60 seconds\n"
            message += f"🆔 <b>ID:</b> {consent_id}\n\n"
            message += f"<b>Click a button below:</b>"
            
            # Create inline keyboard with approve/reject buttons
            reply_markup = {
                "inline_keyboard": [
                    [
                        {"text": "✅ APPROVE", "callback_data": f"approve_{consent_id}"},
                        {"text": "❌ REJECT", "callback_data": f"reject_{consent_id}"}
                    ]
                ]
            }
            
            success = await self.send_message(message, reply_markup=reply_markup)
            if success:
                logger.info(f"📱 Consent request sent for {action} {symbol} (ID: {consent_id})")
                return consent_id
            else:
                # Remove from pending if failed to send
                if consent_id in self.pending_consents:
                    del self.pending_consents[consent_id]
                return None
                
        except Exception as e:
            logger.error(f"Failed to send consent request: {e}")
            return None
    
    def get_pending_consent(self, consent_id: str) -> Optional[Dict]:
        """
        Get pending consent by ID.
        
        Args:
            consent_id: Consent ID
            
        Returns:
            Consent data if found, None otherwise
        """
        return self.pending_consents.get(consent_id)
    
    def remove_pending_consent(self, consent_id: str) -> bool:
        """
        Remove pending consent by ID.
        
        Args:
            consent_id: Consent ID
            
        Returns:
            True if removed, False if not found
        """
        if consent_id in self.pending_consents:
            del self.pending_consents[consent_id]
            return True
        return False
    
    def cleanup_expired_consents(self, timeout_seconds: int = 60):
        """
        Clean up expired consent requests.
        
        Args:
            timeout_seconds: Timeout in seconds
        """
        import time
        current_time = time.time()
        expired_ids = []
        
        for consent_id, consent_data in self.pending_consents.items():
            if current_time - consent_data['timestamp'] > timeout_seconds:
                expired_ids.append(consent_id)
        
        for consent_id in expired_ids:
            del self.pending_consents[consent_id]
            logger.info(f"📱 Expired consent request removed: {consent_id}")
    
    async def send_consent_response(self, consent_id: str, approved: bool, reason: str = "") -> bool:
        """
        Send consent response notification.
        
        Args:
            consent_id: Consent ID
            approved: Whether consent was approved
            reason: Reason for rejection (if applicable)
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.enabled:
            return False
            
        import time
            
        emoji = "✅" if approved else "❌"
        status = "APPROVED" if approved else "REJECTED"
        
        message = f"<b>🔄 CONSENT {status}</b>\n\n"
        message += f"{emoji} <b>ID:</b> {consent_id}\n"
        message += f"⏰ <b>Time:</b> {time.strftime('%H:%M:%S')}\n"
        
        if not approved and reason:
            message += f"📝 <b>Reason:</b> {reason}\n"
        
        logger.info(f"📱 Sending consent response notification: {status} for ID {consent_id}")
        success = await self.send_notification(f"Consent {status}", message, emoji)
        
        if success:
            logger.info(f"📱 Consent response notification sent successfully")
        else:
            logger.error(f"📱 Failed to send consent response notification")
        
        return success
    
    async def handle_incoming_message(self, message_data: Dict) -> bool:
        """
        Handle incoming Telegram message for consent responses.
        
        Args:
            message_data: Telegram message data
            
        Returns:
            True if message was handled, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            # Handle callback queries (button clicks)
            if 'callback_query' in message_data:
                callback_query = message_data['callback_query']
                callback_data = callback_query.get('data', '')
                
                # Check if it's a consent response
                if callback_data.startswith('approve_') or callback_data.startswith('reject_'):
                    parts = callback_data.split('_', 1)  # Split into action and consent_id
                    if len(parts) == 2:
                        action = parts[0].lower()
                        consent_id = parts[1]
                        
                        # Check if consent ID exists
                        consent_data = self.get_pending_consent(consent_id)
                        if consent_data:
                            approved = action == 'approve'
                            logger.info(f"📱 Received consent response: {action} {consent_id}")
                            
                            # Notify the ConsentManager about the response
                            if hasattr(self, 'consent_manager') and self.consent_manager:
                                self.consent_manager.handle_consent_response(consent_id, approved)
                            
                            # Answer the callback query to remove the loading state
                            await self.answer_callback_query(callback_query['id'], f"Consent {action.upper()}ED")
                            
                            return True
                        else:
                            logger.warning(f"📱 Received response for unknown consent ID: {consent_id}")
                            await self.answer_callback_query(callback_query['id'], "Consent request expired")
                            return False
            
            # Handle text messages (fallback for manual typing)
            text = message_data.get('text', '').strip()
            if text:
                # Check if it's a consent response
                if text.startswith('approve ') or text.startswith('reject '):
                    parts = text.split(' ', 2)  # Split into max 3 parts
                    if len(parts) >= 2:
                        action = parts[0].lower()
                        consent_id = parts[1]
                        reason = parts[2] if len(parts) > 2 else ""
                        
                        # Check if consent ID exists
                        consent_data = self.get_pending_consent(consent_id)
                        if consent_data:
                            approved = action == 'approve'
                            logger.info(f"📱 Received consent response: {action} {consent_id}")
                            
                            # Notify the ConsentManager about the response
                            if hasattr(self, 'consent_manager') and self.consent_manager:
                                self.consent_manager.handle_consent_response(consent_id, approved, reason)
                            
                            return True
                        else:
                            logger.warning(f"📱 Received response for unknown consent ID: {consent_id}")
                            return False
            
            return False
            
        except Exception as e:
            logger.error(f"Error handling incoming message: {e}")
            return False
    
    async def answer_callback_query(self, callback_query_id: str, text: str = "") -> bool:
        """
        Answer a callback query to remove the loading state.
        
        Args:
            callback_query_id: The callback query ID
            text: Optional text to show to the user
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
            
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/answerCallbackQuery"
                data = {
                    "callback_query_id": callback_query_id
                }
                
                if text:
                    data["text"] = text
                
                async with session.post(url, json=data, timeout=10) as response:
                    return response.status == 200
                        
        except Exception as e:
            logger.error(f"Failed to answer callback query: {e}")
            return False
    
    async def get_updates(self, offset: int = None, timeout: int = 10) -> list:
        """
        Get updates from Telegram (polling method).
        
        Args:
            offset: Update offset
            timeout: Timeout in seconds
            
        Returns:
            List of updates
        """
        if not self.enabled:
            return []
            
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/getUpdates"
                params = {
                    "timeout": timeout
                }
                
                if offset:
                    params["offset"] = offset
                
                async with session.get(url, params=params, timeout=timeout + 5) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('ok'):
                            return data.get('result', [])
                    return []
                        
        except Exception as e:
            logger.error(f"Failed to get updates: {e}")
            return []
    
    def set_consent_manager(self, consent_manager):
        """Set the consent manager reference for handling responses."""
        self.consent_manager = consent_manager 