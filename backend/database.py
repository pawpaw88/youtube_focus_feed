"""Database connection and initialization for YouTube Focus Feed."""

import aiosqlite
import json
from pathlib import Path
from typing import Optional, Dict, Any, List
import logging

logger = logging.getLogger(__name__)

DATABASE_PATH = Path("data/feed.db")
SCHEMA_PATH = Path("backend/db/schema.sql")


class Database:
    """Database connection manager."""
    
    def __init__(self, db_path: Path = DATABASE_PATH):
        self.db_path = db_path
        self._connection: Optional[aiosqlite.Connection] = None
    
    async def connect(self) -> aiosqlite.Connection:
        """Get or create database connection."""
        if self._connection is None:
            self._connection = await aiosqlite.connect(
                self.db_path,
                check_same_thread=False
            )
            # Enable foreign key constraints
            await self._connection.execute("PRAGMA foreign_keys = ON")
            await self._connection.commit()
        return self._connection
    
    async def close(self):
        """Close database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None
    
    async def initialize_schema(self):
        """Initialize database schema if it doesn't exist."""
        # Ensure data directory exists
        self.db_path.parent.mkdir(exist_ok=True)
        
        conn = await self.connect()
        
        # Check if database is already initialized
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='app_state'"
        )
        exists = await cursor.fetchone()
        await cursor.close()
        
        if not exists:
            logger.info("Initializing database schema...")
            schema_sql = SCHEMA_PATH.read_text()
            await conn.executescript(schema_sql)
            await conn.commit()
            logger.info("Database schema initialized successfully")
    
    async def get_app_state(self, key: str, default: str = "") -> str:
        """Get a value from app_state table."""
        conn = await self.connect()
        cursor = await conn.execute(
            "SELECT value FROM app_state WHERE key = ?", (key,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return row[0] if row else default
    
    async def set_app_state(self, key: str, value: str):
        """Set a value in app_state table."""
        conn = await self.connect()
        await conn.execute(
            "INSERT OR REPLACE INTO app_state (key, value) VALUES (?, ?)",
            (key, value)
        )
        await conn.commit()
    
    async def get_channels(self) -> List[Dict[str, Any]]:
        """Get all channels with tag information."""
        conn = await self.connect()
        cursor = await conn.execute("""
            SELECT id, name, thumbnail_url, uploads_playlist_id, 
                   user_tags, auto_tags, last_fetched_at, created_at
            FROM channels
            ORDER BY name
        """)
        rows = await cursor.fetchall()
        await cursor.close()
        
        channels = []
        for row in rows:
            channel = {
                "id": row[0],
                "name": row[1],
                "thumbnail_url": row[2],
                "uploads_playlist_id": row[3],
                "user_tags": json.loads(row[4] or "[]"),
                "auto_tags": json.loads(row[5] or "[]"),
                "last_fetched_at": row[6],
                "created_at": row[7]
            }
            channels.append(channel)
        
        return channels
    
    async def get_channel(self, channel_id: str) -> Optional[Dict[str, Any]]:
        """Get a single channel by ID."""
        conn = await self.connect()
        cursor = await conn.execute("""
            SELECT id, name, thumbnail_url, uploads_playlist_id, 
                   user_tags, auto_tags, last_fetched_at, created_at
            FROM channels WHERE id = ?
        """, (channel_id,))
        row = await cursor.fetchone()
        await cursor.close()
        
        if not row:
            return None
        
        return {
            "id": row[0],
            "name": row[1],
            "thumbnail_url": row[2],
            "uploads_playlist_id": row[3],
            "user_tags": json.loads(row[4] or "[]"),
            "auto_tags": json.loads(row[5] or "[]"),
            "last_fetched_at": row[6],
            "created_at": row[7]
        }
    
    async def upsert_channel(self, channel_data: Dict[str, Any]):
        """Insert or update a channel."""
        conn = await self.connect()
        await conn.execute("""
            INSERT OR REPLACE INTO channels 
            (id, name, thumbnail_url, uploads_playlist_id, user_tags, auto_tags, last_fetched_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            channel_data["id"],
            channel_data["name"],
            channel_data.get("thumbnail_url"),
            channel_data["uploads_playlist_id"],
            json.dumps(channel_data.get("user_tags", [])),
            json.dumps(channel_data.get("auto_tags", [])),
            channel_data.get("last_fetched_at")
        ))
        await conn.commit()
    
    async def get_videos(
        self,
        since: Optional[str] = None,
        duration: Optional[str] = None,
        tags: Optional[List[str]] = None,
        channel_id: Optional[str] = None,
        watched: Optional[str] = None,
        sort: str = "newest",
        page: int = 1,
        per_page: int = 30
    ) -> Dict[str, Any]:
        """Get videos with filtering and pagination."""
        conn = await self.connect()
        
        # Build WHERE clause
        where_conditions = []
        params = []
        
        if since:
            where_conditions.append("v.published_at >= ?")
            params.append(since)
        
        if duration and duration != "all":
            duration_threshold = int(await self.get_app_state("duration_threshold_minutes", "15")) * 60
            if duration == "short":
                where_conditions.append("v.duration_seconds < ?")
                params.append(duration_threshold)
            elif duration == "long":
                where_conditions.append("v.duration_seconds >= ?")
                params.append(duration_threshold)
        
        if channel_id:
            where_conditions.append("v.channel_id = ?")
            params.append(channel_id)
        
        if watched == "true":
            where_conditions.append("v.watched = TRUE")
        elif watched == "false":
            where_conditions.append("v.watched = FALSE")
        
        if tags:
            # OR logic for tags - video matches if it has any of the listed tags
            tag_conditions = []
            for tag in tags:
                tag_conditions.append("(v.user_tags LIKE ? OR v.auto_tags LIKE ?)")
                tag_pattern = f'%"{tag}"%'
                params.extend([tag_pattern, tag_pattern])
            if tag_conditions:
                where_conditions.append(f"({' OR '.join(tag_conditions)})")
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # Build ORDER BY clause
        order_clause = "v.published_at DESC" if sort == "newest" else "v.published_at ASC"
        
        # Count total results
        count_query = f"""
            SELECT COUNT(*)
            FROM videos v
            JOIN channels c ON v.channel_id = c.id
            WHERE {where_clause}
        """
        cursor = await conn.execute(count_query, params)
        total = (await cursor.fetchone())[0]
        await cursor.close()
        
        # Get paginated results
        offset = (page - 1) * per_page
        query = f"""
            SELECT v.id, v.channel_id, c.name as channel_name, v.title, v.description,
                   v.thumbnail_url, v.published_at, v.duration_seconds, 
                   v.user_tags, v.auto_tags, v.watched, v.watched_at
            FROM videos v
            JOIN channels c ON v.channel_id = c.id
            WHERE {where_clause}
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?
        """
        
        cursor = await conn.execute(query, params + [per_page, offset])
        rows = await cursor.fetchall()
        await cursor.close()
        
        # Build video objects
        videos = []
        duration_threshold = int(await self.get_app_state("duration_threshold_minutes", "15")) * 60
        
        for row in rows:
            # Combine user and auto tags
            user_tags = json.loads(row[8] or "[]")
            auto_tags = json.loads(row[9] or "[]")
            all_tags = list(set(user_tags + auto_tags))  # Remove duplicates
            
            video = {
                "id": row[0],
                "channel_id": row[1],
                "channel_name": row[2],
                "title": row[3],
                "description": row[4],
                "thumbnail_url": row[5],
                "published_at": row[6],
                "duration_seconds": row[7],
                "duration_label": "short" if row[7] < duration_threshold else "long",
                "tags": all_tags,
                "user_tags": user_tags,
                "auto_tags": auto_tags,
                "watched": bool(row[10]),
                "watched_at": row[11]
            }
            videos.append(video)
        
        return {
            "videos": videos,
            "total": total,
            "page": page,
            "per_page": per_page,
            "has_more": offset + per_page < total
        }
    
    async def get_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get a single video by ID."""
        conn = await self.connect()
        cursor = await conn.execute("""
            SELECT v.id, v.channel_id, c.name as channel_name, v.title, v.description,
                   v.thumbnail_url, v.published_at, v.duration_seconds, 
                   v.user_tags, v.auto_tags, v.watched, v.watched_at
            FROM videos v
            JOIN channels c ON v.channel_id = c.id
            WHERE v.id = ?
        """, (video_id,))
        row = await cursor.fetchone()
        await cursor.close()
        
        if not row:
            return None
        
        duration_threshold = int(await self.get_app_state("duration_threshold_minutes", "15")) * 60
        user_tags = json.loads(row[8] or "[]")
        auto_tags = json.loads(row[9] or "[]")
        
        return {
            "id": row[0],
            "channel_id": row[1],
            "channel_name": row[2],
            "title": row[3],
            "description": row[4],
            "thumbnail_url": row[5],
            "published_at": row[6],
            "duration_seconds": row[7],
            "duration_label": "short" if row[7] < duration_threshold else "long",
            "tags": list(set(user_tags + auto_tags)),
            "user_tags": user_tags,
            "auto_tags": auto_tags,
            "watched": bool(row[10]),
            "watched_at": row[11]
        }
    
    async def upsert_video(self, video_data: Dict[str, Any]):
        """Insert or update a video."""
        conn = await self.connect()
        await conn.execute("""
            INSERT OR REPLACE INTO videos 
            (id, channel_id, title, description, thumbnail_url, published_at, 
             duration_seconds, auto_tags, user_tags, watched, watched_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            video_data["id"],
            video_data["channel_id"],
            video_data["title"],
            video_data.get("description", ""),
            video_data["thumbnail_url"],
            video_data["published_at"],
            video_data["duration_seconds"],
            json.dumps(video_data.get("auto_tags", [])),
            json.dumps(video_data.get("user_tags", [])),
            video_data.get("watched", False),
            video_data.get("watched_at")
        ))
        await conn.commit()
    
    async def update_video_watch_status(self, video_id: str, watched: bool, watched_at: Optional[str] = None):
        """Update a video's watch status."""
        conn = await self.connect()
        await conn.execute("""
            UPDATE videos 
            SET watched = ?, watched_at = ?
            WHERE id = ?
        """, (watched, watched_at, video_id))
        await conn.commit()
    
    async def update_video_tags(self, video_id: str, user_tags: List[str]):
        """Update a video's user tags."""
        conn = await self.connect()
        await conn.execute("""
            UPDATE videos 
            SET user_tags = ?
            WHERE id = ?
        """, (json.dumps(user_tags), video_id))
        await conn.commit()
    
    async def update_channel_tags(self, channel_id: str, user_tags: List[str]):
        """Update a channel's user tags."""
        conn = await self.connect()
        await conn.execute("""
            UPDATE channels 
            SET user_tags = ?
            WHERE id = ?
        """, (json.dumps(user_tags), channel_id))
        await conn.commit()
    
    async def get_tag_definitions(self) -> List[Dict[str, Any]]:
        """Get all tag definitions."""
        conn = await self.connect()
        cursor = await conn.execute("""
            SELECT id, name, keywords, color, created_at
            FROM tag_definitions
            ORDER BY name
        """)
        rows = await cursor.fetchall()
        await cursor.close()
        
        tags = []
        for row in rows:
            tag = {
                "id": row[0],
                "name": row[1],
                "keywords": json.loads(row[2] or "[]"),
                "color": row[3],
                "created_at": row[4]
            }
            tags.append(tag)
        
        return tags
    
    async def create_tag_definition(self, name: str, keywords: List[str], color: str = "#6B7280"):
        """Create a new tag definition."""
        conn = await self.connect()
        await conn.execute("""
            INSERT INTO tag_definitions (name, keywords, color)
            VALUES (?, ?, ?)
        """, (name, json.dumps(keywords), color))
        await conn.commit()
    
    async def update_tag_definition(self, tag_id: int, name: str, keywords: List[str], color: str):
        """Update a tag definition."""
        conn = await self.connect()
        await conn.execute("""
            UPDATE tag_definitions 
            SET name = ?, keywords = ?, color = ?
            WHERE id = ?
        """, (name, json.dumps(keywords), color, tag_id))
        await conn.commit()
    
    async def delete_tag_definition(self, tag_id: int):
        """Delete a tag definition."""
        conn = await self.connect()
        await conn.execute("DELETE FROM tag_definitions WHERE id = ?", (tag_id,))
        await conn.commit()


# Global database instance
db = Database()


async def get_database() -> Database:
    """Get the database instance."""
    return db