"""Channel-related API endpoints."""

import logging
from typing import List

from fastapi import APIRouter, HTTPException

from backend.models import ChannelResponse, UpdateChannelTagsRequest
from backend.database import get_database

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/channels", response_model=List[ChannelResponse])
async def get_channels():
    """Get all subscribed channels with their tag information."""
    try:
        db = await get_database()
        channels = await db.get_channels()
        
        return [ChannelResponse(**channel) for channel in channels]
    
    except Exception as e:
        logger.error(f"Error fetching channels: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/channels/{channel_id}", response_model=ChannelResponse)
async def get_channel(channel_id: str):
    """Get a specific channel by ID."""
    try:
        db = await get_database()
        channel = await db.get_channel(channel_id)
        
        if not channel:
            raise HTTPException(status_code=404, detail="Channel not found")
        
        return ChannelResponse(**channel)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching channel {channel_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/channels/{channel_id}/tags")
async def update_channel_tags(channel_id: str, request: UpdateChannelTagsRequest):
    """Set user tags for a channel. All future videos from this channel inherit these tags as defaults."""
    try:
        db = await get_database()
        
        # Check if channel exists
        channel = await db.get_channel(channel_id)
        if not channel:
            raise HTTPException(status_code=404, detail="Channel not found")
        
        # Update tags
        await db.update_channel_tags(channel_id, request.tags)
        
        return {
            "status": "success", 
            "message": "Channel tags updated", 
            "tags": request.tags
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating tags for channel {channel_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/channels/{channel_id}/videos")
async def get_channel_videos(
    channel_id: str,
    page: int = 1,
    per_page: int = 30
):
    """Get videos for a specific channel."""
    try:
        db = await get_database()
        
        # Check if channel exists
        channel = await db.get_channel(channel_id)
        if not channel:
            raise HTTPException(status_code=404, detail="Channel not found")
        
        # Get videos for this channel
        result = await db.get_videos(
            channel_id=channel_id,
            sort="newest",
            page=page,
            per_page=per_page
        )
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching videos for channel {channel_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))