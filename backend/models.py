"""Pydantic models for API requests and responses."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class VideoResponse(BaseModel):
    """Response model for a single video."""
    id: str
    channel_id: str
    channel_name: str
    title: str
    description: str
    thumbnail_url: str
    published_at: str
    duration_seconds: int
    duration_label: str
    tags: List[str]
    user_tags: List[str]
    auto_tags: List[str]
    watched: bool
    watched_at: Optional[str] = None


class VideosResponse(BaseModel):
    """Response model for paginated videos list."""
    videos: List[VideoResponse]
    total: int
    page: int
    per_page: int
    has_more: bool


class ChannelResponse(BaseModel):
    """Response model for a channel."""
    id: str
    name: str
    thumbnail_url: Optional[str] = None
    uploads_playlist_id: str
    user_tags: List[str]
    auto_tags: List[str]
    last_fetched_at: Optional[str] = None
    created_at: str


class TagDefinitionResponse(BaseModel):
    """Response model for a tag definition."""
    id: int
    name: str
    keywords: List[str]
    color: str
    created_at: str


class UpdateVideoTagsRequest(BaseModel):
    """Request model for updating video tags."""
    tags: List[str] = Field(description="List of user tags for the video")


class UpdateChannelTagsRequest(BaseModel):
    """Request model for updating channel tags."""
    tags: List[str] = Field(description="List of user tags for the channel")


class CreateTagDefinitionRequest(BaseModel):
    """Request model for creating a tag definition."""
    name: str = Field(description="Tag name (must be unique)")
    keywords: List[str] = Field(description="Keywords for auto-tagging")
    color: str = Field(default="#6B7280", description="Hex color for UI display")


class UpdateTagDefinitionRequest(BaseModel):
    """Request model for updating a tag definition."""
    name: str = Field(description="Tag name (must be unique)")
    keywords: List[str] = Field(description="Keywords for auto-tagging")
    color: str = Field(description="Hex color for UI display")


class SystemStatusResponse(BaseModel):
    """Response model for system status."""
    last_refresh: Optional[str] = None
    unwatched_videos: int
    total_videos: int
    total_channels: int
    next_refresh: Optional[str] = None
    setup_completed: bool


class AppSettingsResponse(BaseModel):
    """Response model for app settings."""
    refresh_interval_minutes: int
    duration_threshold_minutes: int
    videos_per_page: int
    auto_mark_watched_delay_seconds: int
    dark_mode: bool


class UpdateAppSettingsRequest(BaseModel):
    """Request model for updating app settings."""
    refresh_interval_minutes: Optional[int] = Field(None, ge=5, le=180)
    duration_threshold_minutes: Optional[int] = Field(None, ge=1, le=120)
    videos_per_page: Optional[int] = Field(None, ge=10, le=100)
    auto_mark_watched_delay_seconds: Optional[int] = Field(None, ge=1, le=30)
    dark_mode: Optional[bool] = None


class RefreshResponse(BaseModel):
    """Response model for refresh operation."""
    status: str
    message: str
    videos_added: int = 0
    channels_updated: int = 0


class ErrorResponse(BaseModel):
    """Response model for errors."""
    error: str
    detail: Optional[str] = None


class SetupStatusResponse(BaseModel):
    """Response model for setup status."""
    setup_completed: bool
    credentials_configured: bool
    subscriptions_synced: bool


class SaveCredentialsRequest(BaseModel):
    """Request model for saving Google OAuth credentials."""
    client_id: str = Field(description="Google OAuth Client ID")
    client_secret: str = Field(description="Google OAuth Client Secret")


class OAuthCallbackRequest(BaseModel):
    """Request model for OAuth callback."""
    code: str = Field(description="Authorization code from OAuth callback")