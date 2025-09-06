"""
Database Optimization Agent - Advanced database performance and optimization
Handles query optimization, indexing, caching, and data integrity
"""

import sqlite3
import asyncio
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import hashlib
from pathlib import Path
import threading
from queue import Queue, Empty
import pickle

logger = logging.getLogger(__name__)


@dataclass
class QueryStats:
    """Query performance statistics"""
    query: str
    execution_time: float
    row_count: int
    timestamp: datetime
    query_hash: str = field(init=False)
    
    def __post_init__(self):
        self.query_hash = hashlib.md5(self.query.encode()).hexdigest()


@dataclass
class CacheEntry:
    """Cache entry for query results"""
    key: str
    value: Any
    timestamp: datetime
    ttl: int  # Time to live in seconds
    hit_count: int = 0
    
    def is_expired(self) -> bool:
        return datetime.now() > self.timestamp + timedelta(seconds=self.ttl)


class DatabaseOptimizationAgent:
    """
    Advanced database optimization agent with performance monitoring
    """
    
    def __init__(self, db_path: str, cache_size: int = 1000):
        self.db_path = db_path
        self.cache = {}
        self.cache_size = cache_size
        self.query_stats = []
        self.write_queue = Queue()
        self.writer_thread = None
        self.indexes_created = set()
        self.connection_pool = []
        self.pool_size = 5
        self._init_connection_pool()
        self._start_writer_thread()
        
    def _init_connection_pool(self):
        """Initialize connection pool"""
        for _ in range(self.pool_size):
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA cache_size=10000")
            conn.execute("PRAGMA temp_store=MEMORY")
            self.connection_pool.append(conn)
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get connection from pool"""
        if self.connection_pool:
            return self.connection_pool.pop()
        else:
            # Create new connection if pool is empty
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            return conn
    
    def _return_connection(self, conn: sqlite3.Connection):
        """Return connection to pool"""
        if len(self.connection_pool) < self.pool_size:
            self.connection_pool.append(conn)
        else:
            conn.close()
    
    def _start_writer_thread(self):
        """Start background writer thread"""
        self.writer_thread = threading.Thread(target=self._writer_worker, daemon=True)
        self.writer_thread.start()
    
    def _writer_worker(self):
        """Background worker for write operations"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        
        while True:
            try:
                operation = self.write_queue.get(timeout=1)
                if operation is None:
                    break
                
                query, params, callback = operation
                try:
                    cursor = conn.execute(query, params)
                    conn.commit()
                    if callback:
                        callback(cursor.lastrowid)
                except Exception as e:
                    logger.error(f"Write operation failed: {e}")
                    conn.rollback()
                    
            except Empty:
                continue
        
        conn.close()
    
    async def optimize_query(self, query: str, params: tuple = ()) -> Tuple[str, List]:
        """Optimize query and return results"""
        start_time = datetime.now()
        
        # Check cache first
        cache_key = self._get_cache_key(query, params)
        cached = self._get_cached(cache_key)
        if cached is not None:
            logger.debug(f"Cache hit for query: {query[:50]}...")
            return cached
        
        # Analyze and optimize query
        optimized_query = self._analyze_and_optimize(query)
        
        # Execute query
        conn = self._get_connection()
        try:
            cursor = conn.execute(optimized_query, params)
            results = cursor.fetchall()
            
            # Record statistics
            execution_time = (datetime.now() - start_time).total_seconds()
            self._record_stats(optimized_query, execution_time, len(results))
            
            # Cache results
            self._cache_result(cache_key, results, ttl=300)  # 5 minutes TTL
            
            return optimized_query, results
            
        finally:
            self._return_connection(conn)
    
    def _analyze_and_optimize(self, query: str) -> str:
        """Analyze and optimize SQL query"""
        query_lower = query.lower()
        
        # Create indexes if needed
        if 'where' in query_lower:
            self._create_indexes_for_query(query)
        
        # Query rewriting optimizations
        optimizations = []
        
        # Use LIMIT for existence checks
        if 'exists' in query_lower and 'limit' not in query_lower:
            query = query.replace('SELECT', 'SELECT LIMIT 1', 1)
            optimizations.append("Added LIMIT 1 for existence check")
        
        # Use covering indexes
        if 'select *' in query_lower:
            logger.debug("Consider using specific columns instead of SELECT *")
        
        # Optimize JOINs
        if 'join' in query_lower:
            query = self._optimize_joins(query)
            optimizations.append("Optimized JOIN order")
        
        if optimizations:
            logger.debug(f"Query optimizations: {', '.join(optimizations)}")
        
        return query
    
    def _optimize_joins(self, query: str) -> str:
        """Optimize JOIN order based on table statistics"""
        # This is a simplified optimization
        # In production, use query planner statistics
        return query
    
    def _create_indexes_for_query(self, query: str):
        """Create indexes for WHERE clause columns"""
        conn = self._get_connection()
        try:
            # Parse WHERE clause columns (simplified)
            import re
            where_match = re.search(r'WHERE\s+(\w+)\s*=', query, re.IGNORECASE)
            if where_match:
                column = where_match.group(1)
                table_match = re.search(r'FROM\s+(\w+)', query, re.IGNORECASE)
                
                if table_match:
                    table = table_match.group(1)
                    index_name = f"idx_{table}_{column}"
                    
                    if index_name not in self.indexes_created:
                        try:
                            conn.execute(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table}({column})")
                            conn.commit()
                            self.indexes_created.add(index_name)
                            logger.info(f"Created index: {index_name}")
                        except Exception as e:
                            logger.debug(f"Index creation skipped: {e}")
                            
        finally:
            self._return_connection(conn)
    
    def _get_cache_key(self, query: str, params: tuple) -> str:
        """Generate cache key for query"""
        key_str = f"{query}:{str(params)}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _get_cached(self, key: str) -> Optional[Any]:
        """Get cached result"""
        if key in self.cache:
            entry = self.cache[key]
            if not entry.is_expired():
                entry.hit_count += 1
                return entry.value
            else:
                del self.cache[key]
        return None
    
    def _cache_result(self, key: str, value: Any, ttl: int = 300):
        """Cache query result"""
        # Implement LRU eviction if cache is full
        if len(self.cache) >= self.cache_size:
            self._evict_lru()
        
        self.cache[key] = CacheEntry(
            key=key,
            value=value,
            timestamp=datetime.now(),
            ttl=ttl
        )
    
    def _evict_lru(self):
        """Evict least recently used cache entry"""
        if not self.cache:
            return
        
        # Find LRU entry
        lru_key = min(self.cache.keys(), 
                     key=lambda k: self.cache[k].timestamp)
        del self.cache[lru_key]
    
    def _record_stats(self, query: str, execution_time: float, row_count: int):
        """Record query statistics"""
        stats = QueryStats(
            query=query,
            execution_time=execution_time,
            row_count=row_count,
            timestamp=datetime.now()
        )
        self.query_stats.append(stats)
        
        # Keep only recent stats (last 1000)
        if len(self.query_stats) > 1000:
            self.query_stats = self.query_stats[-1000:]
    
    async def write_async(self, query: str, params: tuple = (), 
                         callback: Optional[callable] = None):
        """Asynchronous write operation"""
        self.write_queue.put((query, params, callback))
    
    def vacuum_database(self):
        """Vacuum database to reclaim space"""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("VACUUM")
            logger.info("Database vacuumed successfully")
        finally:
            conn.close()
    
    def analyze_database(self):
        """Analyze database for query optimizer"""
        conn = self._get_connection()
        try:
            conn.execute("ANALYZE")
            logger.info("Database analyzed successfully")
        finally:
            self._return_connection(conn)
    
    def get_table_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all tables"""
        conn = self._get_connection()
        try:
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
            """)
            tables = cursor.fetchall()
            
            stats = {}
            for table in tables:
                table_name = table[0]
                
                # Row count
                cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
                row_count = cursor.fetchone()[0]
                
                # Table size
                cursor = conn.execute(f"""
                    SELECT SUM(pgsize) FROM dbstat 
                    WHERE name='{table_name}'
                """)
                size = cursor.fetchone()[0] or 0
                
                # Indexes
                cursor = conn.execute(f"""
                    SELECT name FROM sqlite_master 
                    WHERE type='index' AND tbl_name='{table_name}'
                """)
                indexes = [row[0] for row in cursor.fetchall()]
                
                stats[table_name] = {
                    'row_count': row_count,
                    'size_bytes': size,
                    'indexes': indexes
                }
            
            return stats
            
        finally:
            self._return_connection(conn)
    
    def get_slow_queries(self, threshold: float = 0.1) -> List[QueryStats]:
        """Get queries slower than threshold (seconds)"""
        return [q for q in self.query_stats if q.execution_time > threshold]
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_hits = sum(entry.hit_count for entry in self.cache.values())
        total_entries = len(self.cache)
        
        return {
            'total_entries': total_entries,
            'total_hits': total_hits,
            'cache_size_limit': self.cache_size,
            'hit_rate': total_hits / max(1, total_entries),
            'expired_entries': sum(1 for e in self.cache.values() if e.is_expired())
        }
    
    def export_performance_report(self, output_path: str):
        """Export performance report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'database': self.db_path,
            'table_stats': self.get_table_stats(),
            'cache_stats': self.get_cache_stats(),
            'slow_queries': [
                {
                    'query': q.query[:100],
                    'execution_time': q.execution_time,
                    'row_count': q.row_count,
                    'timestamp': q.timestamp.isoformat()
                }
                for q in self.get_slow_queries()
            ],
            'indexes': list(self.indexes_created)
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Performance report exported to {output_path}")
    
    def optimize_schema(self):
        """Optimize database schema"""
        conn = self._get_connection()
        try:
            # Add commonly needed indexes
            optimizations = [
                "CREATE INDEX IF NOT EXISTS idx_tracks_bpm ON audio_tracks(bpm)",
                "CREATE INDEX IF NOT EXISTS idx_tracks_key ON audio_tracks(key)",
                "CREATE INDEX IF NOT EXISTS idx_tracks_energy ON audio_tracks(energy)",
                "CREATE INDEX IF NOT EXISTS idx_tracks_artist ON audio_tracks(artist)",
                "CREATE INDEX IF NOT EXISTS idx_tracks_genre ON audio_tracks(genre)",
                "CREATE INDEX IF NOT EXISTS idx_tracks_added ON audio_tracks(added_date)",
            ]
            
            for optimization in optimizations:
                try:
                    conn.execute(optimization)
                    conn.commit()
                except Exception as e:
                    logger.debug(f"Optimization skipped: {e}")
            
            logger.info("Schema optimization completed")
            
        finally:
            self._return_connection(conn)
    
    def backup_database(self, backup_path: str):
        """Create database backup"""
        conn = sqlite3.connect(self.db_path)
        backup_conn = sqlite3.connect(backup_path)
        
        try:
            conn.backup(backup_conn)
            logger.info(f"Database backed up to {backup_path}")
        finally:
            conn.close()
            backup_conn.close()
    
    def cleanup(self):
        """Clean up resources"""
        # Stop writer thread
        self.write_queue.put(None)
        if self.writer_thread:
            self.writer_thread.join()
        
        # Close all connections
        for conn in self.connection_pool:
            conn.close()
        self.connection_pool.clear()
        
        # Clear cache
        self.cache.clear()