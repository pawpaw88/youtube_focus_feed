"""Background refresh scheduler for YouTube videos."""

import asyncio
import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from backend.database import get_database
from backend.services.youtube import get_youtube_client

logger = logging.getLogger(__name__)


class RefreshScheduler:
    """Handles background refresh scheduling."""
    
    def __init__(self):
        self.scheduler: Optional[AsyncIOScheduler] = None
        self._refresh_job_id = "video_refresh"
    
    async def start(self):
        """Start the background scheduler."""
        if self.scheduler is not None:
            logger.warning("Scheduler already started")
            return
        
        self.scheduler = AsyncIOScheduler()
        self.scheduler.start()
        logger.info("Background scheduler started")
        
        # Schedule initial refresh job
        await self._schedule_refresh_job()
    
    async def stop(self):
        """Stop the background scheduler."""
        if self.scheduler:
            self.scheduler.shutdown(wait=False)
            self.scheduler = None
            logger.info("Background scheduler stopped")
    
    async def _schedule_refresh_job(self):
        """Schedule or reschedule the video refresh job."""
        if not self.scheduler:
            return
        
        # Get current refresh interval from database
        db = await get_database()
        interval_str = await db.get_app_state("refresh_interval_minutes", "30")
        interval_minutes = int(interval_str)
        
        # Remove existing job if it exists
        if self.scheduler.get_job(self._refresh_job_id):
            self.scheduler.remove_job(self._refresh_job_id)
            logger.info(f"Removed existing refresh job")
        
        # Add new job with updated interval
        self.scheduler.add_job(
            self._refresh_videos,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id=self._refresh_job_id,
            name="Video Refresh",
            max_instances=1,  # Don't run multiple instances
            replace_existing=True
        )
        
        logger.info(f"Scheduled video refresh every {interval_minutes} minutes")
    
    async def _refresh_videos(self):
        """Background video refresh task."""
        try:
            logger.info("Starting background video refresh...")
            
            youtube = await get_youtube_client()
            
            # Check if authenticated
            if not youtube.is_authenticated():
                logger.warning("YouTube client not authenticated, skipping refresh")
                return
            
            # Perform refresh
            result = await youtube.refresh_all_channels()
            
            # Update last refresh timestamp
            db = await get_database()
            await db.set_app_state("last_refresh_time", datetime.utcnow().isoformat())
            
            logger.info(
                f"Background refresh completed: "
                f"{result['videos_added']} videos added, "
                f"{result['channels_updated']} channels updated"
            )
        
        except Exception as e:
            logger.error(f"Background refresh failed: {e}")
    
    async def update_refresh_interval(self, minutes: int):
        """Update the refresh interval and reschedule."""
        if not self.scheduler:
            logger.warning("Scheduler not started, cannot update interval")
            return
        
        # Save new interval to database
        db = await get_database()
        await db.set_app_state("refresh_interval_minutes", str(minutes))
        
        # Reschedule the job
        await self._schedule_refresh_job()
        logger.info(f"Updated refresh interval to {minutes} minutes")
    
    async def trigger_immediate_refresh(self):
        """Trigger an immediate refresh without waiting for the schedule."""
        if not self.scheduler:
            logger.warning("Scheduler not started, cannot trigger refresh")
            return
        
        # Run refresh in background
        asyncio.create_task(self._refresh_videos())
        logger.info("Triggered immediate background refresh")


# Global scheduler instance
refresh_scheduler = RefreshScheduler()


async def get_scheduler() -> RefreshScheduler:
    """Get the refresh scheduler instance."""
    return refresh_scheduler