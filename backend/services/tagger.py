"""Auto-tagging engine for videos and channels."""

import logging
from typing import List, Set, Dict, Any
import re

from backend.database import get_database

logger = logging.getLogger(__name__)


class VideoTagger:
    """Handles automatic tagging of videos based on title, description, and channel."""
    
    def __init__(self):
        self._tag_definitions: List[Dict[str, Any]] = []
        self._last_refresh = None
    
    async def _load_tag_definitions(self):
        """Load tag definitions from database."""
        db = await get_database()
        self._tag_definitions = await db.get_tag_definitions()
        logger.debug(f"Loaded {len(self._tag_definitions)} tag definitions")
    
    async def tag_video(
        self,
        title: str,
        description: str,
        channel_tags: List[str]
    ) -> List[str]:
        """Auto-tag a video based on its content and channel."""
        # Load fresh tag definitions
        await self._load_tag_definitions()
        
        # Start with channel-level tags
        matched_tags: Set[str] = set(channel_tags)
        
        # Combine title and description for matching
        text = f"{title} {description}".lower()
        
        # Match against tag definitions
        for tag_def in self._tag_definitions:
            tag_name = tag_def['name']
            keywords = tag_def['keywords']
            
            # Check if any keyword matches
            if self._matches_keywords(text, keywords):
                matched_tags.add(tag_name)
        
        # Return sorted list
        result = sorted(list(matched_tags))
        logger.debug(f"Auto-tagged video '{title[:50]}...' with tags: {result}")
        return result
    
    def _matches_keywords(self, text: str, keywords: List[str]) -> bool:
        """Check if text matches any of the keywords."""
        for keyword in keywords:
            keyword_lower = keyword.lower()
            
            # Simple substring match first
            if keyword_lower in text:
                return True
            
            # Word boundary match for better precision
            pattern = r'\b' + re.escape(keyword_lower) + r'\b'
            if re.search(pattern, text):
                return True
        
        return False
    
    async def suggest_tags_for_text(self, text: str) -> List[str]:
        """Suggest tags for arbitrary text (useful for UI)."""
        await self._load_tag_definitions()
        
        text_lower = text.lower()
        suggestions = []
        
        for tag_def in self._tag_definitions:
            if self._matches_keywords(text_lower, tag_def['keywords']):
                suggestions.append(tag_def['name'])
        
        return sorted(suggestions)
    
    async def retag_all_videos(self) -> int:
        """Re-run auto-tagging on all videos (useful after tag definition changes)."""
        db = await get_database()
        
        # Get all videos with their channel tags
        videos_data = await db.get_videos(page=1, per_page=10000)  # Get all videos
        updated_count = 0
        
        for video in videos_data['videos']:
            try:
                # Get channel tags
                channel = await db.get_channel(video['channel_id'])
                channel_tags = channel.get('user_tags', []) if channel else []
                
                # Re-run auto-tagging
                new_auto_tags = await self.tag_video(
                    video['title'],
                    video.get('description', ''),
                    channel_tags
                )
                
                # Update video if auto tags changed
                if set(new_auto_tags) != set(video['auto_tags']):
                    await db.upsert_video({
                        **video,
                        'auto_tags': new_auto_tags
                    })
                    updated_count += 1
                    logger.debug(f"Updated auto tags for video: {video['title'][:50]}...")
            
            except Exception as e:
                logger.error(f"Failed to retag video {video['id']}: {e}")
                continue
        
        logger.info(f"Re-tagged {updated_count} videos")
        return updated_count


# Global tagger instance
video_tagger = VideoTagger()


async def get_tagger() -> VideoTagger:
    """Get the video tagger instance."""
    return video_tagger