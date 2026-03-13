"""YouTube API client for fetching subscriptions and videos."""

import os
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from pathlib import Path
import isodate

import google.auth.exceptions
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from backend.config import get_config
from backend.database import get_database

logger = logging.getLogger(__name__)

# OAuth 2.0 scopes
SCOPES = ['https://www.googleapis.com/auth/youtube.readonly']
CREDENTIALS_FILE = Path("data/credentials.json")


class YouTubeAPIError(Exception):
    """Custom exception for YouTube API errors."""
    pass


class YouTubeClient:
    """YouTube Data API v3 client."""
    
    def __init__(self):
        self.config = get_config()
        self.service = None
        self._credentials: Optional[Credentials] = None
    
    def _get_oauth_flow(self) -> Flow:
        """Create OAuth flow for authentication."""
        if not self.config.credentials_configured:
            raise YouTubeAPIError("Google OAuth credentials not configured")
        
        # Build redirect URI from config
        redirect_uri = f"http://{self.config.host}:{self.config.port}/oauth/callback"
        
        client_config = {
            "web": {
                "client_id": self.config.google_client_id,
                "client_secret": self.config.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri]
            }
        }
        
        flow = Flow.from_client_config(client_config, SCOPES)
        flow.redirect_uri = redirect_uri
        return flow
    
    def get_authorization_url(self) -> str:
        """Get authorization URL for OAuth flow."""
        flow = self._get_oauth_flow()
        auth_url, _ = flow.authorization_url(prompt='consent')
        return auth_url
    
    def exchange_auth_code(self, authorization_code: str):
        """Exchange authorization code for credentials."""
        flow = self._get_oauth_flow()
        try:
            flow.fetch_token(code=authorization_code)
            self._save_credentials(flow.credentials)
            self._credentials = flow.credentials
            logger.info("OAuth credentials saved successfully")
        except Exception as e:
            logger.error(f"Failed to exchange auth code: {e}")
            raise YouTubeAPIError(f"OAuth exchange failed: {e}")
    
    def _save_credentials(self, credentials: Credentials):
        """Save credentials to file."""
        creds_data = {
            'token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'token_uri': credentials.token_uri,
            'client_id': credentials.client_id,
            'client_secret': credentials.client_secret,
            'scopes': credentials.scopes
        }
        
        CREDENTIALS_FILE.parent.mkdir(exist_ok=True)
        with open(CREDENTIALS_FILE, 'w') as f:
            json.dump(creds_data, f, indent=2)
        logger.info(f"Credentials saved to {CREDENTIALS_FILE}")
    
    def _load_credentials(self) -> Optional[Credentials]:
        """Load credentials from file."""
        if not CREDENTIALS_FILE.exists():
            return None
        
        try:
            with open(CREDENTIALS_FILE, 'r') as f:
                creds_data = json.load(f)
            
            credentials = Credentials(
                token=creds_data.get('token'),
                refresh_token=creds_data.get('refresh_token'),
                token_uri=creds_data.get('token_uri'),
                client_id=creds_data.get('client_id'),
                client_secret=creds_data.get('client_secret'),
                scopes=creds_data.get('scopes')
            )
            
            # Refresh if needed
            if credentials.expired:
                logger.info("Refreshing expired credentials")
                credentials.refresh(Request())
                self._save_credentials(credentials)
            
            return credentials
            
        except Exception as e:
            logger.error(f"Failed to load credentials: {e}")
            return None
    
    async def authenticate(self) -> bool:
        """Authenticate with YouTube API."""
        self._credentials = self._load_credentials()
        
        if not self._credentials:
            logger.info("No valid credentials found")
            return False
        
        try:
            self.service = build('youtube', 'v3', credentials=self._credentials)
            logger.info("YouTube API client initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize YouTube API client: {e}")
            return False
    
    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self.service is not None
    
    async def get_subscriptions(self) -> List[Dict[str, Any]]:
        """Fetch user's YouTube subscriptions."""
        if not self.service:
            raise YouTubeAPIError("Not authenticated")
        
        channels = []
        next_page_token = None
        
        try:
            while True:
                request = self.service.subscriptions().list(
                    part='snippet',
                    mine=True,
                    maxResults=50,
                    pageToken=next_page_token
                )
                response = request.execute()
                
                for item in response['items']:
                    snippet = item['snippet']
                    channel_id = snippet['resourceId']['channelId']
                    
                    # Generate uploads playlist ID (channel ID with 'UC' -> 'UU')
                    uploads_playlist_id = 'UU' + channel_id[2:] if channel_id.startswith('UC') else channel_id
                    
                    channel = {
                        'id': channel_id,
                        'name': snippet['title'],
                        'thumbnail_url': snippet['thumbnails']['default']['url'],
                        'uploads_playlist_id': uploads_playlist_id
                    }
                    channels.append(channel)
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
                
                logger.info(f"Fetched {len(channels)} subscriptions so far...")
        
        except HttpError as e:
            logger.error(f"YouTube API error fetching subscriptions: {e}")
            raise YouTubeAPIError(f"Failed to fetch subscriptions: {e}")
        
        logger.info(f"Fetched {len(channels)} subscriptions total")
        return channels
    
    async def get_playlist_videos(
        self,
        playlist_id: str,
        since: Optional[datetime] = None,
        max_results: int = 50
    ) -> List[Dict[str, Any]]:
        """Fetch videos from a playlist (usually uploads playlist)."""
        if not self.service:
            raise YouTubeAPIError("Not authenticated")
        
        videos = []
        next_page_token = None
        
        try:
            while True:
                request = self.service.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=playlist_id,
                    maxResults=min(max_results, 50),
                    pageToken=next_page_token
                )
                response = request.execute()
                
                for item in response['items']:
                    snippet = item['snippet']
                    
                    # Parse published date
                    published_str = snippet['publishedAt']
                    published_at = datetime.fromisoformat(published_str.replace('Z', '+00:00'))
                    
                    # If we have a since date and this video is older, stop
                    if since and published_at <= since:
                        logger.info(f"Reached videos older than {since}, stopping")
                        return videos
                    
                    video_data = {
                        'id': snippet['resourceId']['videoId'],
                        'title': snippet['title'],
                        'description': snippet['description'],
                        'thumbnail_url': snippet['thumbnails']['medium']['url'],
                        'published_at': published_at.isoformat(),
                        'channel_id': snippet['channelId']
                    }
                    videos.append(video_data)
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
                
                # Rate limiting - small delay between requests
                import asyncio
                await asyncio.sleep(0.2)
        
        except HttpError as e:
            logger.error(f"YouTube API error fetching playlist {playlist_id}: {e}")
            # Don't raise error for individual playlist failures
            return []
        
        return videos
    
    async def get_video_details(self, video_ids: List[str]) -> List[Dict[str, Any]]:
        """Fetch detailed information for videos (duration, etc.)."""
        if not self.service:
            raise YouTubeAPIError("Not authenticated")
        
        if not video_ids:
            return []
        
        # YouTube API allows up to 50 video IDs per request
        video_details = []
        
        for i in range(0, len(video_ids), 50):
            batch_ids = video_ids[i:i+50]
            
            try:
                request = self.service.videos().list(
                    part='contentDetails',
                    id=','.join(batch_ids)
                )
                response = request.execute()
                
                for item in response['items']:
                    video_id = item['id']
                    duration_iso = item['contentDetails']['duration']
                    
                    # Parse ISO 8601 duration (e.g., PT4M13S)
                    try:
                        duration = isodate.parse_duration(duration_iso)
                        duration_seconds = int(duration.total_seconds())
                    except Exception as e:
                        logger.warning(f"Failed to parse duration '{duration_iso}' for video {video_id}: {e}")
                        duration_seconds = 0
                    
                    video_details.append({
                        'id': video_id,
                        'duration_seconds': duration_seconds
                    })
                
                # Rate limiting
                import asyncio
                await asyncio.sleep(0.2)
                
            except HttpError as e:
                logger.error(f"YouTube API error fetching video details: {e}")
                # Continue with other batches
                continue
        
        return video_details
    
    async def sync_subscriptions(self) -> int:
        """Sync user subscriptions with database."""
        if not self.service:
            raise YouTubeAPIError("Not authenticated")
        
        db = await get_database()
        
        # Fetch subscriptions from YouTube
        logger.info("Fetching subscriptions from YouTube...")
        subscriptions = await self.get_subscriptions()
        
        # Update database
        updated_count = 0
        for sub in subscriptions:
            await db.upsert_channel({
                'id': sub['id'],
                'name': sub['name'],
                'thumbnail_url': sub['thumbnail_url'],
                'uploads_playlist_id': sub['uploads_playlist_id'],
                'user_tags': [],
                'auto_tags': []
            })
            updated_count += 1
        
        logger.info(f"Synced {updated_count} subscriptions to database")
        return updated_count
    
    async def refresh_channel_videos(self, channel_id: str) -> int:
        """Refresh videos for a specific channel."""
        if not self.service:
            raise YouTubeAPIError("Not authenticated")
        
        db = await get_database()
        channel = await db.get_channel(channel_id)
        
        if not channel:
            logger.warning(f"Channel {channel_id} not found in database")
            return 0
        
        # Determine since date - use last fetched or default time window
        since = None
        if channel.get('last_fetched_at'):
            try:
                since = datetime.fromisoformat(channel['last_fetched_at'])
                # Ensure timezone info
                if since.tzinfo is None:
                    since = since.replace(tzinfo=timezone.utc)
            except Exception:
                logger.warning(f"Invalid last_fetched_at for channel {channel_id}")
        
        if not since:
            # Use default time window
            days_back = self.config.default_time_window_days
            since = datetime.utcnow().replace(tzinfo=timezone.utc) - timedelta(days=days_back)
        
        logger.info(f"Fetching videos for {channel['name']} since {since}")
        
        # Fetch videos from uploads playlist
        videos = await self.get_playlist_videos(
            channel['uploads_playlist_id'],
            since=since
        )
        
        if not videos:
            logger.info(f"No new videos found for {channel['name']}")
            # Update last_fetched_at even if no videos
            await db.upsert_channel({
                **channel,
                'last_fetched_at': datetime.utcnow().isoformat()
            })
            return 0
        
        # Get video details (duration, etc.)
        video_ids = [v['id'] for v in videos]
        details = await self.get_video_details(video_ids)
        details_map = {d['id']: d for d in details}
        
        # Auto-tag and save videos
        from backend.services.tagger import get_tagger
        tagger = await get_tagger()
        
        videos_added = 0
        for video in videos:
            # Add duration info
            video_detail = details_map.get(video['id'], {})
            video['duration_seconds'] = video_detail.get('duration_seconds', 0)
            
            # Auto-tag the video
            channel_tags = channel.get('user_tags', [])
            auto_tags = await tagger.tag_video(
                video['title'],
                video.get('description', ''),
                channel_tags
            )
            video['auto_tags'] = auto_tags
            video['user_tags'] = []
            
            # Save to database
            await db.upsert_video(video)
            videos_added += 1
        
        # Update channel's last_fetched_at
        await db.upsert_channel({
            **channel,
            'last_fetched_at': datetime.utcnow().isoformat()
        })
        
        logger.info(f"Added {videos_added} new videos for {channel['name']}")
        return videos_added
    
    async def refresh_all_channels(self) -> Dict[str, int]:
        """Refresh videos for all channels."""
        if not self.service:
            raise YouTubeAPIError("Not authenticated")
        
        db = await get_database()
        channels = await db.get_channels()
        
        total_videos = 0
        channels_updated = 0
        
        for channel in channels:
            try:
                videos_added = await self.refresh_channel_videos(channel['id'])
                total_videos += videos_added
                if videos_added > 0:
                    channels_updated += 1
            except Exception as e:
                logger.error(f"Failed to refresh channel {channel['name']}: {e}")
                continue
        
        logger.info(f"Refresh complete: {total_videos} videos added, {channels_updated} channels updated")
        return {
            'videos_added': total_videos,
            'channels_updated': channels_updated
        }


# Global YouTube client instance
youtube_client = YouTubeClient()


async def get_youtube_client() -> YouTubeClient:
    """Get the YouTube client instance."""
    return youtube_client