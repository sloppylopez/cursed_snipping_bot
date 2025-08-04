"""
Logging utilities for the Snipper Bot.

This module provides centralized logging configuration and setup.
"""

import sys
from loguru import logger


def setup_logger(minimal_logging: bool = False, log_level: str = "INFO") -> None:
    """
    Set up logging configuration for the bot.
    
    Args:
        minimal_logging: If True, only show errors and critical events
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    # Remove default logger
    logger.remove()
    
    if minimal_logging:
        # Only show errors for minimal logging
        logger.add(
            lambda msg: print(msg, end=""),
            level="ERROR",
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        )
    else:
        # Show all levels for verbose logging
        logger.add(
            lambda msg: print(msg, end=""),
            level=log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        )


def get_logger(name: str = None):
    """
    Get a logger instance.
    
    Args:
        name: Logger name (optional)
        
    Returns:
        Logger instance
    """
    if name:
        return logger.bind(name=name)
    return logger 