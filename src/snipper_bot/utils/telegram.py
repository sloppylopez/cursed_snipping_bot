"""
Telegram notification service for the Snipper Bot.

This module provides functionality to send notifications via Telegram.
"""

import asyncio
import aiohttp
from typing import Optional, Dict, Any
from loguru import logger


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
        
        if self.enabled:
            logger.info(f"📱 Telegram notifications enabled for chat {chat_id}")
        else:
            logger.warning("📱 Telegram notifications disabled - missing token or chat ID")
    
    async def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        """
        Send a message via Telegram.
        
        Args:
            message: Message to send
            parse_mode: Parse mode (HTML, Markdown, etc.)
            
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