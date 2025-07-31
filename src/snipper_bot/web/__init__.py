"""
Web interface module for the Snipper Bot.

This module provides FastAPI-based web dashboard functionality including:
- Real-time trading dashboard
- WebSocket connections for live updates  
- REST API endpoints for bot control
- Interactive trading interface
"""

from .api import SnipperBotAPI, app

__all__ = ["SnipperBotAPI", "app"]
