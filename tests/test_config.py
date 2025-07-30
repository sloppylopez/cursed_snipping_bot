"""
Tests for configuration module.
"""

import pytest
import os
from unittest.mock import patch

from snipper_bot.configs.optimized_config import OptimizedConfig


class TestOptimizedConfig:
    """Test cases for OptimizedConfig class."""
    
    def test_default_config(self):
        """Test default configuration values."""
        with patch.dict(os.environ, {}, clear=True):
            config = OptimizedConfig()
            
            assert config.BINANCE_TESTNET is False
            assert config.SCAN_INTERVAL_SECONDS == 3
            assert config.PROFIT_TAKE_PERCENTAGE == 50
            assert config.STOP_LOSS_PERCENTAGE == 15
            assert config.TRAILING_STOP_ENABLED is True
            assert config.PARTIAL_TAKE_PROFIT is True
    
    def test_testnet_config(self):
        """Test testnet configuration."""
        with patch.dict(os.environ, {'BINANCE_TESTNET': 'true'}, clear=True):
            config = OptimizedConfig()
            
            assert config.BINANCE_TESTNET is True
            assert config.MINIMAL_LOGGING is False  # Verbose by default for testnet
    
    def test_live_config(self):
        """Test live configuration."""
        with patch.dict(os.environ, {'BINANCE_TESTNET': 'false'}, clear=True):
            config = OptimizedConfig()
            
            assert config.BINANCE_TESTNET is False
            assert config.MINIMAL_LOGGING is True  # Minimal by default for live
    
    def test_custom_trading_params(self):
        """Test custom trading parameters."""
        env_vars = {
            'PROFIT_TAKE_PERCENTAGE': '100',
            'STOP_LOSS_PERCENTAGE': '20',
            'ALLOCATION_PERCENTAGE': '15',
            'MAX_TRADES_PER_DAY': '5'
        }
        
        with patch.dict(os.environ, env_vars, clear=True):
            config = OptimizedConfig()
            
            assert config.PROFIT_TAKE_PERCENTAGE == 100
            assert config.STOP_LOSS_PERCENTAGE == 20
            assert config.ALLOCATION_PERCENTAGE == 15
            assert config.MAX_TRADES_PER_DAY == 5
    
    def test_expand_env_vars(self):
        """Test environment variable expansion."""
        with patch.dict(os.environ, {'MY_API_KEY': 'test_key_123'}, clear=True):
            config = OptimizedConfig()
            
            # Test expansion of ${VARIABLE} syntax
            result = config.expand_env_vars('${MY_API_KEY}')
            assert result == 'test_key_123'
            
            # Test non-expandable value
            result = config.expand_env_vars('direct_value')
            assert result == 'direct_value'
            
            # Test missing variable
            result = config.expand_env_vars('${MISSING_VAR}')
            assert result == '${MISSING_VAR}'  # Returns original if not found 