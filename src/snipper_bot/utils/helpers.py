"""
Helper functions for the Snipper Bot.

This module contains validation, formatting, and utility functions.
"""

import os
import re
from typing import Optional, Dict, Any


def validate_api_keys(api_key: str, secret_key: str) -> bool:
    """
    Validate Binance API keys format.
    
    Args:
        api_key: Binance API key
        secret_key: Binance secret key
        
    Returns:
        True if keys are valid, False otherwise
    """
    if not api_key or not secret_key:
        return False
    
    # Basic format validation (Binance keys are typically 64 characters)
    if len(api_key) < 10 or len(secret_key) < 10:
        return False
    
    # Check for common invalid patterns
    if api_key.lower() in ['your_api_key', 'api_key', '']:
        return False
    
    if secret_key.lower() in ['your_secret_key', 'secret_key', '']:
        return False
    
    return True


def format_currency(amount: float, currency: str = "USDC") -> str:
    """
    Format currency amount for display.
    
    Args:
        amount: Amount to format
        currency: Currency symbol
        
    Returns:
        Formatted currency string
    """
    if currency == "USDC":
        return f"${amount:.2f}"
    elif currency == "USD":
        return f"${amount:.2f}"
    else:
        return f"{amount:.6f} {currency}"


def format_percentage(value: float) -> str:
    """
    Format percentage for display.
    
    Args:
        value: Percentage value
        
    Returns:
        Formatted percentage string
    """
    return f"{value:+.2f}%"


def safe_float(value: Any, default: float = 0.0) -> float:
    """
    Safely convert value to float.
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
        
    Returns:
        Float value or default
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """
    Safely convert value to integer.
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
        
    Returns:
        Integer value or default
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def calculate_pnl(entry_price: float, current_price: float, quantity: float) -> Dict[str, float]:
    """
    Calculate profit and loss.
    
    Args:
        entry_price: Entry price
        current_price: Current price
        quantity: Quantity
        
    Returns:
        Dictionary with P&L data
    """
    price_change = current_price - entry_price
    price_change_pct = (price_change / entry_price) * 100
    pnl_usdc = price_change * quantity
    
    return {
        'price_change': price_change,
        'price_change_pct': price_change_pct,
        'pnl_usdc': pnl_usdc,
        'entry_price': entry_price,
        'current_price': current_price,
        'quantity': quantity
    }


def is_valid_symbol(symbol: str) -> bool:
    """
    Validate trading symbol format.
    
    Args:
        symbol: Trading symbol (e.g., 'BTCUSDC')
        
    Returns:
        True if symbol is valid, False otherwise
    """
    if not symbol:
        return False
    
    # Basic validation: should contain letters and end with USDC
    pattern = r'^[A-Z0-9]+USDC$'
    return bool(re.match(pattern, symbol))


def get_env_bool(key: str, default: bool = False) -> bool:
    """
    Get boolean value from environment variable.
    
    Args:
        key: Environment variable key
        default: Default value
        
    Returns:
        Boolean value
    """
    value = os.getenv(key, str(default)).lower()
    return value in ('true', '1', 'yes', 'on') 