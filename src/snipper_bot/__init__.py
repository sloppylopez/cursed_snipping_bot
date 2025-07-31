"""
Snipper Bot - Ultra-Fast Binance New Listing Sniper Bot

A professional-grade Python trading bot that automatically detects and trades 
new coin listings on Binance with smart profit-taking strategies.

Author: Snipper Bot Team
Version: 2.0.0
License: MIT
"""

__version__ = "2.0.0"
__author__ = "Snipper Bot Team"
__description__ = "Ultra-Fast Binance New Listing Sniper Bot"

# Core imports
from .core.bot import FastTradingBot
from .core.database import TradeDatabase

# Strategy imports
from .strategies.fast_strategy import FastTradingStrategy

# Client imports
from .clients.fast_binance_client import FastBinanceClient

# Config imports
from .configs.optimized_config import OptimizedConfig

# Utility imports
from .utils.logger import setup_logger
from .utils.helpers import validate_api_keys
from .utils.telegram import TelegramNotifier

__all__ = [
    "FastTradingBot",
    "TradeDatabase", 
    "FastTradingStrategy",
    "FastBinanceClient",
    "OptimizedConfig",
    "setup_logger",
    "validate_api_keys",
    "TelegramNotifier",
]
