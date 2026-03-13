"""System-related API endpoints."""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException

from backend.models import (
    SystemStatusResponse, 
    AppSettingsResponse, 
    UpdateAppSettingsRequest, 
    RefreshResponse,
    SetupStatusResponse,
    SaveCredentialsRequest,
    OAuthCallbackRequest
)
from backend.database import get_database
from backend.config import get_config
from backend.services.youtube import get_youtube_client

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/status", response_model=SystemStatusResponse)
async def get_system_status():
    """Get current app status: last refresh time, video counts, etc."""
    try:
        db = await get_database()
        
        # Get video counts
        all_videos = await db.get_videos(page=1, per_page=1)
        total_videos = all_videos['total']
        
        unwatched_videos = await db.get_videos(watched="false", page=1, per_page=1)
        unwatched_count = unwatched_videos['total']
        
        # Get channel count
        channels = await db.get_channels()
        total_channels = len(channels)
        
        # Get last refresh time (could be stored in app_state)
        last_refresh = await db.get_app_state("last_refresh_time")
        
        # Get setup status
        setup_completed = await db.get_app_state("setup_completed", "false")
        
        return SystemStatusResponse(
            last_refresh=last_refresh if last_refresh else None,
            unwatched_videos=unwatched_count,
            total_videos=total_videos,
            total_channels=total_channels,
            next_refresh=None,  # TODO: Calculate based on scheduler
            setup_completed=setup_completed.lower() == "true"
        )
    
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/settings", response_model=AppSettingsResponse)
async def get_settings():
    """Get current app settings."""
    try:
        db = await get_database()
        
        # Get settings from database
        refresh_interval = int(await db.get_app_state("refresh_interval_minutes", "30"))
        duration_threshold = int(await db.get_app_state("duration_threshold_minutes", "15"))
        videos_per_page = int(await db.get_app_state("videos_per_page", "30"))
        auto_mark_delay = int(await db.get_app_state("auto_mark_watched_delay_seconds", "5"))
        dark_mode = (await db.get_app_state("dark_mode", "true")).lower() == "true"
        
        return AppSettingsResponse(
            refresh_interval_minutes=refresh_interval,
            duration_threshold_minutes=duration_threshold,
            videos_per_page=videos_per_page,
            auto_mark_watched_delay_seconds=auto_mark_delay,
            dark_mode=dark_mode
        )
    
    except Exception as e:
        logger.error(f"Error getting settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/settings", response_model=AppSettingsResponse)
async def update_settings(request: UpdateAppSettingsRequest):
    """Update app settings."""
    try:
        db = await get_database()
        
        # Update provided settings
        updates = {}
        if request.refresh_interval_minutes is not None:
            updates["refresh_interval_minutes"] = str(request.refresh_interval_minutes)
        if request.duration_threshold_minutes is not None:
            updates["duration_threshold_minutes"] = str(request.duration_threshold_minutes)
        if request.videos_per_page is not None:
            updates["videos_per_page"] = str(request.videos_per_page)
        if request.auto_mark_watched_delay_seconds is not None:
            updates["auto_mark_watched_delay_seconds"] = str(request.auto_mark_watched_delay_seconds)
        if request.dark_mode is not None:
            updates["dark_mode"] = str(request.dark_mode).lower()
        
        # Save updates to database
        for key, value in updates.items():
            await db.set_app_state(key, value)
        
        # Return current settings
        return await get_settings()
    
    except Exception as e:
        logger.error(f"Error updating settings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_videos():
    """Manually trigger a video fetch for all channels."""
    try:
        youtube = await get_youtube_client()
        
        if not youtube.is_authenticated():
            raise HTTPException(
                status_code=401, 
                detail="YouTube API not authenticated. Please complete setup first."
            )
        
        # Trigger refresh
        logger.info("Starting manual video refresh...")
        result = await youtube.refresh_all_channels()
        
        # Update last refresh timestamp
        db = await get_database()
        await db.set_app_state("last_refresh_time", datetime.utcnow().isoformat())
        
        return RefreshResponse(
            status="success",
            message=f"Refresh completed: {result['videos_added']} videos added, {result['channels_updated']} channels updated",
            videos_added=result['videos_added'],
            channels_updated=result['channels_updated']
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during manual refresh: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-subscriptions")
async def sync_subscriptions():
    """Re-fetch user's subscription list from YouTube and update channels table."""
    try:
        youtube = await get_youtube_client()
        
        if not youtube.is_authenticated():
            raise HTTPException(
                status_code=401, 
                detail="YouTube API not authenticated. Please complete setup first."
            )
        
        # Sync subscriptions
        logger.info("Starting subscription sync...")
        updated_count = await youtube.sync_subscriptions()
        
        return {
            "status": "success",
            "message": f"Synced {updated_count} subscriptions",
            "updated_count": updated_count
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing subscriptions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mark-visit")
async def mark_visit():
    """Mark the current time as last visit timestamp."""
    try:
        db = await get_database()
        current_time = datetime.utcnow().isoformat()
        await db.set_app_state("last_visit_timestamp", current_time)
        
        return {"status": "success", "timestamp": current_time}
    
    except Exception as e:
        logger.error(f"Error marking visit: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/setup-status", response_model=SetupStatusResponse)
async def get_setup_status():
    """Check the current setup status."""
    try:
        config = get_config()
        db = await get_database()
        
        # Check if credentials are configured
        credentials_configured = config.credentials_configured
        
        # Check if OAuth credentials file exists
        oauth_completed = config.credentials_file_exists
        
        # Check if subscriptions have been synced
        channels = await db.get_channels()
        subscriptions_synced = len(channels) > 0
        
        # Overall setup completion
        setup_completed = credentials_configured and oauth_completed and subscriptions_synced
        
        return SetupStatusResponse(
            setup_completed=setup_completed,
            credentials_configured=credentials_configured and oauth_completed,
            subscriptions_synced=subscriptions_synced
        )
    
    except Exception as e:
        logger.error(f"Error getting setup status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/setup/credentials")
async def save_credentials(request: SaveCredentialsRequest):
    """Save Google OAuth credentials to config."""
    try:
        config = get_config()
        config.set("google_client_id", request.client_id)
        config.set("google_client_secret", request.client_secret)
        config.save_config()
        
        return {"status": "success", "message": "Credentials saved"}
    
    except Exception as e:
        logger.error(f"Error saving credentials: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/setup/auth-url")
async def get_auth_url():
    """Get OAuth authorization URL for YouTube authentication."""
    try:
        youtube = await get_youtube_client()
        auth_url = youtube.get_authorization_url()
        
        return {"auth_url": auth_url}
    
    except Exception as e:
        logger.error(f"Error getting auth URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/setup/oauth-callback")
async def oauth_callback(request: OAuthCallbackRequest):
    """Handle OAuth callback with authorization code."""
    try:
        youtube = await get_youtube_client()
        youtube.exchange_auth_code(request.code)
        
        # Try to authenticate
        authenticated = await youtube.authenticate()
        if not authenticated:
            raise HTTPException(status_code=500, detail="Failed to authenticate after OAuth")
        
        return {"status": "success", "message": "OAuth authentication completed"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in OAuth callback: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/setup/complete")
async def complete_setup():
    """Mark setup as completed."""
    try:
        db = await get_database()
        await db.set_app_state("setup_completed", "true")
        
        return {"status": "success", "message": "Setup completed"}
    
    except Exception as e:
        logger.error(f"Error completing setup: {e}")
        raise HTTPException(status_code=500, detail=str(e))