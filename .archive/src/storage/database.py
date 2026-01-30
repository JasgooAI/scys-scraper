"""SQLite 数据库操作模块 - 生财有术抓取系统"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

from utils.config import config
from utils.logger import logger


class Database:
    """数据库管理器"""

    def __init__(self):
        self.db_path = config.db_path
        self._ensure_db_exists()

    def _ensure_db_exists(self) -> None:
        """确保数据库和表存在"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 精华帖表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    author TEXT,
                    content TEXT,
                    summary TEXT,
                    keywords TEXT,
                    tags TEXT,
                    published_at TEXT,
                    fetched_at TEXT NOT NULL,
                    file_path TEXT,
                    feishu_url TEXT,
                    feishu_title TEXT,
                    is_read INTEGER DEFAULT 0,
                    is_favorite INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            ''')

            # 风向标表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS opportunities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    author TEXT,
                    content TEXT,
                    summary TEXT,
                    keywords TEXT,
                    tags TEXT,
                    category TEXT,
                    published_at TEXT,
                    fetched_at TEXT NOT NULL,
                    file_path TEXT,
                    external_url TEXT,
                    is_read INTEGER DEFAULT 0,
                    is_favorite INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            ''')

            # 抓取日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS fetch_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fetch_type TEXT NOT NULL,
                    fetched_at TEXT NOT NULL,
                    status TEXT,
                    article_count INTEGER DEFAULT 0,
                    error_message TEXT
                )
            ''')

            # 索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_date ON articles(fetched_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_opportunities_url ON opportunities(url)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_opportunities_date ON opportunities(fetched_at)')

            conn.commit()
            logger.debug("数据库初始化完成")

    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def is_new_article(self, url: str) -> bool:
        """检查精华帖是否为新"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM articles WHERE url = ?', (url,))
            return cursor.fetchone() is None

    def is_new_opportunity(self, url: str) -> bool:
        """检查风向标是否为新"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM opportunities WHERE url = ?', (url,))
            return cursor.fetchone() is None

    def add_article(self, article: dict) -> Optional[int]:
        """添加新精华帖"""
        if not self.is_new_article(article['url']):
            return None

        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO articles (
                    url, title, author, content, summary, keywords, tags,
                    published_at, fetched_at, file_path, feishu_url, feishu_title, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                article['url'],
                article['title'],
                article.get('author'),
                article.get('content'),
                article.get('summary'),
                article.get('keywords'),
                article.get('tags'),
                article.get('published_at'),
                now,
                article.get('file_path'),
                article.get('feishu_url'),
                article.get('feishu_title'),
                now
            ))
            conn.commit()
            logger.debug(f"添加精华帖: {article['title']}")
            return cursor.lastrowid

    def add_opportunity(self, opportunity: dict) -> Optional[int]:
        """添加新风向标"""
        if not self.is_new_opportunity(opportunity['url']):
            return None

        now = datetime.now().isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO opportunities (
                    url, title, author, content, summary, keywords, tags,
                    category, published_at, fetched_at, file_path, external_url, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                opportunity['url'],
                opportunity['title'],
                opportunity.get('author'),
                opportunity.get('content'),
                opportunity.get('summary'),
                opportunity.get('keywords'),
                opportunity.get('tags'),
                opportunity.get('category'),
                opportunity.get('published_at'),
                now,
                opportunity.get('file_path'),
                opportunity.get('external_url'),
                now
            ))
            conn.commit()
            logger.debug(f"添加风向标: {opportunity['title']}")
            return cursor.lastrowid

    def log_fetch(self, fetch_type: str, status: str, count: int = 0, error: str = None) -> None:
        """记录抓取日志"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO fetch_logs (fetch_type, fetched_at, status, article_count, error_message)
                VALUES (?, ?, ?, ?, ?)
            ''', (fetch_type, datetime.now().isoformat(), status, count, error))
            conn.commit()

    def get_today_articles(self) -> list:
        """获取今日精华帖"""
        today = datetime.now().strftime('%Y-%m-%d')
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM articles
                WHERE DATE(fetched_at) = ?
                ORDER BY fetched_at DESC
            ''', (today,))
            return [dict(row) for row in cursor.fetchall()]

    def get_today_opportunities(self) -> list:
        """获取今日风向标"""
        today = datetime.now().strftime('%Y-%m-%d')
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM opportunities
                WHERE DATE(fetched_at) = ?
                ORDER BY fetched_at DESC
            ''', (today,))
            return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> dict:
        """获取统计信息"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute('SELECT COUNT(*) FROM articles')
            total_articles = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM opportunities')
            total_opportunities = cursor.fetchone()[0]

            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute('SELECT COUNT(*) FROM articles WHERE DATE(fetched_at) = ?', (today,))
            today_articles = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM opportunities WHERE DATE(fetched_at) = ?', (today,))
            today_opportunities = cursor.fetchone()[0]

            return {
                'total_articles': total_articles,
                'total_opportunities': total_opportunities,
                'today_articles': today_articles,
                'today_opportunities': today_opportunities,
            }


# 全局数据库实例
db = Database()
