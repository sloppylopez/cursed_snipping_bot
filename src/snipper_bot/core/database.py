import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional
from loguru import logger

class TradeDatabase:
    def __init__(self, db_file: str = 'trades.db'):
        self.db_file = db_file
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            
            # Table for tracking new listings
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS new_listings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    base_asset TEXT NOT NULL,
                    quote_asset TEXT NOT NULL,
                    listing_time TIMESTAMP NOT NULL,
                    initial_price REAL,
                    volume_24h REAL,
                    market_cap REAL,
                    status TEXT DEFAULT 'detected',
                    error_status TEXT DEFAULT NULL,
                    error_message TEXT DEFAULT NULL,
                    last_error_time TIMESTAMP DEFAULT NULL
                )
            ''')
            
            # Check if error_status column exists, if not add it
            cursor.execute("PRAGMA table_info(new_listings)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'error_status' not in columns:
                cursor.execute('ALTER TABLE new_listings ADD COLUMN error_status TEXT DEFAULT NULL')
                cursor.execute('ALTER TABLE new_listings ADD COLUMN error_message TEXT DEFAULT NULL')
                cursor.execute('ALTER TABLE new_listings ADD COLUMN last_error_time TIMESTAMP DEFAULT NULL')
                logger.info("Added error tracking columns to new_listings table")
            
            # Table for tracking trades
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL NOT NULL,
                    total_cost REAL NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    status TEXT DEFAULT 'open',
                    profit_loss REAL DEFAULT 0,
                    close_price REAL,
                    close_time TIMESTAMP,
                    listing_id INTEGER,
                    environment TEXT DEFAULT 'testnet',
                    FOREIGN KEY (listing_id) REFERENCES new_listings (id)
                )
            ''')
            
            # Check if environment column exists, if not add it
            cursor.execute("PRAGMA table_info(trades)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'environment' not in columns:
                cursor.execute('ALTER TABLE trades ADD COLUMN environment TEXT DEFAULT "testnet"')
                logger.info("Added environment column to trades table")
            
            # Table for tracking daily trade limits
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE UNIQUE NOT NULL,
                    trade_count INTEGER DEFAULT 0,
                    total_volume REAL DEFAULT 0
                )
            ''')
            
            # Table for storing position-specific stop loss configurations
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS position_stop_loss (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT UNIQUE NOT NULL,
                    stop_loss_percentage REAL NOT NULL,
                    stop_loss_price REAL NOT NULL,
                    entry_price REAL NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            conn.commit()
    
    def add_new_listing(self, symbol: str, base_asset: str, quote_asset: str, 
                       initial_price: float = None, volume_24h: float = None, 
                       market_cap: float = None) -> int:
        """Add a new listing to the database"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO new_listings 
                    (symbol, base_asset, quote_asset, listing_time, initial_price, volume_24h, market_cap)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (symbol, base_asset, quote_asset, datetime.now(), 
                     initial_price, volume_24h, market_cap))
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error adding new listing: {e}")
            return None
    
    def add_new_listing_with_time(self, symbol: str, base_asset: str, quote_asset: str, 
                                 initial_price: float = None, volume_24h: float = None, 
                                 market_cap: float = None, listing_time: datetime = None) -> int:
        """Add a new listing to the database with custom timestamp"""
        if listing_time is None:
            listing_time = datetime.now()
            
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO new_listings 
                    (symbol, base_asset, quote_asset, listing_time, initial_price, volume_24h, market_cap)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (symbol, base_asset, quote_asset, listing_time, 
                     initial_price, volume_24h, market_cap))
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error adding new listing: {e}")
            return None
    
    def record_trade(self, symbol: str, side: str, quantity: float, price: float, 
                    total_cost: float, listing_id: int = None, profit_loss: float = None, 
                    environment: str = 'testnet') -> int:
        """Record a new trade"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                
                # For SELL trades, calculate P&L if not provided
                if side == 'SELL' and profit_loss is None:
                    # Find the corresponding BUY trade to calculate P&L
                    cursor.execute('''
                        SELECT price, total_cost FROM trades 
                        WHERE symbol = ? AND side = 'BUY' AND status = 'open'
                        ORDER BY timestamp DESC LIMIT 1
                    ''', (symbol,))
                    buy_trade = cursor.fetchone()
                    
                    if buy_trade:
                        buy_price, buy_total = buy_trade
                        profit_loss = total_cost - buy_total
                
                cursor.execute('''
                    INSERT INTO trades 
                    (symbol, side, quantity, price, total_cost, timestamp, listing_id, profit_loss, status, environment)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (symbol, side, quantity, price, total_cost, datetime.now(), listing_id, profit_loss, 'closed' if side == 'SELL' else 'open', environment))
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error recording trade: {e}")
            return None
    
    def update_trade_status(self, trade_id: int, status: str, 
                          close_price: float = None, profit_loss: float = None):
        """Update trade status and close information"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                if close_price and profit_loss is not None:
                    cursor.execute('''
                        UPDATE trades 
                        SET status = ?, close_price = ?, profit_loss = ?, close_time = ?
                        WHERE id = ?
                    ''', (status, close_price, profit_loss, datetime.now(), trade_id))
                else:
                    cursor.execute('''
                        UPDATE trades 
                        SET status = ?
                        WHERE id = ?
                    ''', (status, trade_id))
                conn.commit()
        except Exception as e:
            logger.error(f"Error updating trade status: {e}")
    
    def get_daily_trade_count(self, date: str = None, environment: str = None) -> int:
        """Get daily trade count, optionally filtered by environment"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                if environment:
                    cursor.execute('''
                        SELECT COUNT(*) FROM trades 
                        WHERE DATE(timestamp) = ? AND environment = ?
                    ''', (date, environment))
                else:
                    cursor.execute('''
                        SELECT COUNT(*) FROM trades WHERE DATE(timestamp) = ?
                    ''', (date,))
                return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Error getting daily trade count: {e}")
            return 0
    
    def increment_daily_trade_count(self, date: str = None):
        """Increment the daily trade count"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO daily_trades (date, trade_count)
                    VALUES (?, COALESCE((SELECT trade_count FROM daily_trades WHERE date = ?), 0) + 1)
                ''', (date, date))
                conn.commit()
        except Exception as e:
            logger.error(f"Error incrementing daily trade count: {e}")
    
    def get_open_trades(self, environment: str = None) -> List[Dict]:
        """Get all open trades, optionally filtered by environment"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                if environment:
                    cursor.execute('''
                        SELECT id, symbol, side, quantity, price, total_cost, timestamp, environment
                        FROM trades WHERE status = 'open' AND environment = ?
                    ''', (environment,))
                else:
                    cursor.execute('''
                        SELECT id, symbol, side, quantity, price, total_cost, timestamp, environment
                        FROM trades WHERE status = 'open'
                    ''')
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting open trades: {e}")
            return []
    
    def get_trades_by_environment(self, environment: str, limit: int = 50) -> List[Dict]:
        """Get trades for a specific environment"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, symbol, side, quantity, price, total_cost, timestamp, 
                           status, profit_loss, close_price, close_time, environment
                    FROM trades 
                    WHERE environment = ?
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (environment, limit))
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting trades for environment {environment}: {e}")
            return []
    

    
    def get_recent_listings(self, hours: int = 24) -> List[Dict]:
        """Get recent listings within specified hours"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM new_listings 
                    WHERE listing_time >= datetime('now', '-{} hours')
                    ORDER BY listing_time DESC
                '''.format(hours))
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting recent listings: {e}")
            return []
    
    def update_listing_error_status(self, symbol: str, error_status: str, error_message: str = None):
        """Update error status for a listing"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE new_listings 
                    SET error_status = ?, error_message = ?, last_error_time = ?
                    WHERE symbol = ?
                ''', (error_status, error_message, datetime.now(), symbol))
                conn.commit()
                logger.info(f"Updated error status for {symbol}: {error_status}")
        except Exception as e:
            logger.error(f"Error updating listing error status for {symbol}: {e}")
    
    def clear_listing_error_status(self, symbol: str):
        """Clear error status for a listing (when it becomes available again)"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE new_listings 
                    SET error_status = NULL, error_message = NULL, last_error_time = NULL
                    WHERE symbol = ?
                ''', (symbol,))
                conn.commit()
                logger.info(f"Cleared error status for {symbol}")
        except Exception as e:
            logger.error(f"Error clearing listing error status for {symbol}: {e}")
    
    def is_symbol_traded(self, symbol: str) -> bool:
        """Check if a symbol has been traded before"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT COUNT(*) FROM trades WHERE symbol = ?
                ''', (symbol,))
                return cursor.fetchone()[0] > 0
        except Exception as e:
            logger.error(f"Error checking if symbol traded: {e}")
            return False
    
    def clean_database(self) -> Dict[str, int]:
        """Clean the database by removing old data"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                
                # Count records before cleaning
                cursor.execute("SELECT COUNT(*) FROM new_listings")
                listings_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM trades")
                trades_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM daily_trades")
                daily_trades_count = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM position_stop_loss")
                stop_loss_count = cursor.fetchone()[0]
                
                # Delete old data (keep last 7 days)
                cursor.execute('''
                    DELETE FROM new_listings 
                    WHERE listing_time < datetime('now', '-7 days')
                ''')
                
                cursor.execute('''
                    DELETE FROM trades 
                    WHERE timestamp < datetime('now', '-7 days')
                ''')
                
                cursor.execute('''
                    DELETE FROM daily_trades 
                    WHERE date < date('now', '-7 days')
                ''')
                
                # Clean inactive stop loss configurations
                cursor.execute('''
                    DELETE FROM position_stop_loss 
                    WHERE is_active = 0 OR updated_at < datetime('now', '-30 days')
                ''')
                
                conn.commit()
                
                return {
                    'listings_cleaned': listings_count,
                    'trades_cleaned': trades_count,
                    'daily_trades_cleaned': daily_trades_count,
                    'stop_loss_cleaned': stop_loss_count
                }
        except Exception as e:
            logger.error(f"Error cleaning database: {e}")
            return {}
    
    def save_position_stop_loss(self, symbol: str, stop_loss_percentage: float, 
                               stop_loss_price: float, entry_price: float) -> bool:
        """Save position-specific stop loss configuration"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                now = datetime.now()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO position_stop_loss 
                    (symbol, stop_loss_percentage, stop_loss_price, entry_price, created_at, updated_at, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, 1)
                ''', (symbol, stop_loss_percentage, stop_loss_price, entry_price, now, now))
                
                conn.commit()
                logger.info(f"Saved stop loss for {symbol}: {stop_loss_percentage}% at ${stop_loss_price:.6f}")
                return True
        except Exception as e:
            logger.error(f"Error saving stop loss for {symbol}: {e}")
            return False
    
    def get_position_stop_loss(self, symbol: str) -> Optional[Dict]:
        """Get position-specific stop loss configuration"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT stop_loss_percentage, stop_loss_price, entry_price, created_at, updated_at
                    FROM position_stop_loss 
                    WHERE symbol = ? AND is_active = 1
                ''', (symbol,))
                
                result = cursor.fetchone()
                if result:
                    return {
                        'stop_loss_percentage': result[0],
                        'stop_loss_price': result[1],
                        'entry_price': result[2],
                        'created_at': result[3],
                        'updated_at': result[4]
                    }
                return None
        except Exception as e:
            logger.error(f"Error getting stop loss for {symbol}: {e}")
            return None
    
    def deactivate_position_stop_loss(self, symbol: str) -> bool:
        """Deactivate position-specific stop loss configuration"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE position_stop_loss 
                    SET is_active = 0, updated_at = ?
                    WHERE symbol = ?
                ''', (datetime.now(), symbol))
                
                conn.commit()
                logger.info(f"Deactivated stop loss for {symbol}")
                return True
        except Exception as e:
            logger.error(f"Error deactivating stop loss for {symbol}: {e}")
            return False
    
    def get_all_active_stop_losses(self) -> List[Dict]:
        """Get all active position-specific stop loss configurations"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT symbol, stop_loss_percentage, stop_loss_price, entry_price, created_at, updated_at
                    FROM position_stop_loss 
                    WHERE is_active = 1
                    ORDER BY updated_at DESC
                ''')
                
                results = cursor.fetchall()
                return [
                    {
                        'symbol': row[0],
                        'stop_loss_percentage': row[1],
                        'stop_loss_price': row[2],
                        'entry_price': row[3],
                        'created_at': row[4],
                        'updated_at': row[5]
                    }
                    for row in results
                ]
        except Exception as e:
            logger.error(f"Error getting all stop losses: {e}")
            return [] 

    def get_trade_environment_stats(self) -> Dict[str, int]:
        """Get trade count statistics by environment"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT environment, COUNT(*) as count
                    FROM trades 
                    GROUP BY environment
                ''')
                stats = {}
                for row in cursor.fetchall():
                    stats[row[0]] = row[1]
                return stats
        except Exception as e:
            logger.error(f"Error getting trade environment stats: {e}")
            return {} 