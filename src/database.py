import sqlite3
import os
import re
from pathlib import Path
from typing import List, Dict, Optional
from src.config import DB_PATH


def _get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    with _get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_type TEXT NOT NULL CHECK(source_type IN ('url', 'file', 'youtube', 'pdf', 'image')),
                source_path TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'processed' CHECK(status IN ('processed', 'needs_tag_review')),
                processed_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
                title, 
                summary, 
                tags, 
                content='articles', 
                content_rowid='id'
            )
        """)
        
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles
            BEGIN
                INSERT INTO articles_fts(rowid, title, summary, tags)
                VALUES (new.id, new.title, new.summary, new.tags);
            END
        """)
        
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS articles_ad AFTER DELETE ON articles
            BEGIN
                INSERT INTO articles_fts(articles_fts, rowid, title, summary, tags)
                VALUES ('delete', old.id, old.title, old.summary, old.tags);
            END
        """)
        
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS articles_aU AFTER UPDATE ON articles
            BEGIN
                INSERT INTO articles_fts(articles_fts, rowid, title, summary, tags)
                VALUES ('delete', old.id, old.title, old.summary, old.tags);
                INSERT INTO articles_fts(rowid, title, summary, tags)
                VALUES (new.id, new.title, new.summary, new.tags);
            END
        """)
        
        conn.commit()


def is_already_processed(source_path: str) -> bool:
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT id FROM articles WHERE source_path = ?", 
            (source_path,)
        )
        return cursor.fetchone() is not None


def save_article(
    source_type: str, 
    source_path: str, 
    title: str, 
    summary: str, 
    tags: List[str], 
    status: str = 'processed'
) -> int:
    tags_str = ",".join(tags)
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO articles (source_type, source_path, title, summary, tags, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (source_type, source_path, title, summary, tags_str, status)
        )
        conn.commit()
        return cursor.lastrowid


def update_article_tags(article_id: int, tags: List[str], status: str = 'processed') -> None:
    tags_str = ",".join(tags)
    with _get_connection() as conn:
        conn.execute(
            """
            UPDATE articles 
            SET tags = ?, status = ?
            WHERE id = ?
            """,
            (tags_str, status, article_id)
        )
        conn.commit()


def get_unreviewed_articles() -> List[Dict]:
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, source_type, source_path, title, summary, tags, status, processed_at
            FROM articles
            WHERE status = 'needs_tag_review'
            ORDER BY processed_at DESC
            """
        )
        return [dict(row) for row in cursor.fetchall()]


def get_all_articles(limit: int = 50) -> List[Dict]:
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, source_type, source_path, title, summary, tags, status, processed_at
            FROM articles
            ORDER BY processed_at DESC
            LIMIT ?
            """,
            (limit,)
        )
        return [dict(row) for row in cursor.fetchall()]


def get_article_by_id(article_id: int) -> Optional[Dict]:
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, source_type, source_path, title, summary, tags, status, processed_at
            FROM articles
            WHERE id = ?
            """,
            (article_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def delete_article(article_id: int) -> Optional[Dict]:
    article = get_article_by_id(article_id)
    if not article:
        return None

    with _get_connection() as conn:
        conn.execute("DELETE FROM articles WHERE id = ?", (article_id,))
        conn.commit()
    return article


def search_articles(query: str, limit: int = 6) -> List[Dict]:
    tokens = re.findall(r"[\w]+", query, re.UNICODE)
    valid_tokens = [t for t in tokens if len(t) > 1]
    if not valid_tokens:
        return []

    fts_query = " OR ".join(f'"{token}"*' for token in valid_tokens)

    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT 
                a.id, 
                a.source_type, 
                a.source_path, 
                a.title, 
                a.summary, 
                a.tags, 
                a.status, 
                a.processed_at,
                snippet(articles_fts, 0, '...', '...', '...', 10) as title_snippet,
                snippet(articles_fts, 1, '...', '...', '...', 30) as summary_snippet
            FROM articles a
            JOIN articles_fts ON a.id = articles_fts.rowid
            WHERE articles_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (fts_query, limit)
        )
        return [dict(row) for row in cursor.fetchall()]
