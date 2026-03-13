"""Video-related API endpoints."""

import logging
from datetime import datetime, timedelta
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from backend.models import (
    VideosResponse, VideoResponse, UpdateVideoTagsRequest, ErrorResponse
)
from backend.database import get_database

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/videos", response_model=VideosResponse)
async def get_videos(
    since: Optional[str] = Query(None, description="Only videos published after this time (ISO 8601)"),
    duration: Optional[str] = Query("all", description="Filter by duration: 'short', 'long', or 'all'"),
    tags: Optional[str] = Query(None, description="Comma-separated list of tags to filter by"),
    channel_id: Optional[str] = Query(None, description="Filter to specific channel"),
    watched: Optional[str] = Query("all", description="Filter by watch status: 'true', 'false', or 'all'"),
    sort: str = Query("newest", description="Sort order: 'newest' or 'oldest'"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page")
):
    """Get videos with filtering and pagination."""
    try:
        db = await get_database()
        
        # Parse tags if provided
        tag_list = None
        if tags:
            tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
        
        # Handle default 'since' logic - show last 30 days by default
        if not since:
            since_dt = datetime.utcnow() - timedelta(days=30)
            since = since_dt.isoformat()
        
        # Validate watched parameter
        if watched not in ["all", "true", "false"]:
            watched = "all"
        
        result = await db.get_videos(
            since=since,
            duration=duration,
            tags=tag_list,
            channel_id=channel_id,
            watched=watched if watched != "all" else None,
            sort=sort,
            page=page,
            per_page=per_page
        )
        
        return VideosResponse(**result)
    
    except Exception as e:
        logger.error(f"Error fetching videos: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/videos/{video_id}", response_model=VideoResponse)
async def get_video(video_id: str):
    """Get a specific video by ID."""
    try:
        db = await get_database()
        video = await db.get_video(video_id)
        
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        return VideoResponse(**video)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/videos/{video_id}/watch")
async def mark_video_watched(video_id: str):
    """Mark a video as watched."""
    try:
        db = await get_database()
        
        # Check if video exists
        video = await db.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Update watch status
        watched_at = datetime.utcnow().isoformat()
        await db.update_video_watch_status(video_id, True, watched_at)
        
        return {"status": "success", "message": "Video marked as watched"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking video {video_id} as watched: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/videos/{video_id}/unwatch")
async def mark_video_unwatched(video_id: str):
    """Mark a video as unwatched."""
    try:
        db = await get_database()
        
        # Check if video exists
        video = await db.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Update watch status
        await db.update_video_watch_status(video_id, False, None)
        
        return {"status": "success", "message": "Video marked as unwatched"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking video {video_id} as unwatched: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/videos/{video_id}/tags")
async def update_video_tags(video_id: str, request: UpdateVideoTagsRequest):
    """Update user tags for a specific video."""
    try:
        db = await get_database()
        
        # Check if video exists
        video = await db.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Update tags
        await db.update_video_tags(video_id, request.tags)
        
        return {"status": "success", "message": "Video tags updated", "tags": request.tags}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating tags for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/videos/bulk-watch")
async def bulk_mark_watched(video_ids: List[str]):
    """Mark multiple videos as watched."""
    try:
        db = await get_database()
        watched_at = datetime.utcnow().isoformat()
        updated_count = 0
        
        for video_id in video_ids:
            try:
                video = await db.get_video(video_id)
                if video:
                    await db.update_video_watch_status(video_id, True, watched_at)
                    updated_count += 1
            except Exception as e:
                logger.warning(f"Failed to mark video {video_id} as watched: {e}")
                continue
        
        return {
            "status": "success", 
            "message": f"Marked {updated_count} videos as watched",
            "updated_count": updated_count
        }
    
    except Exception as e:
        logger.error(f"Error in bulk mark watched: {e}")
        raise HTTPException(status_code=500, detail=str(e))