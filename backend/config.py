"""Configuration management for YouTube Focus Feed."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

CONFIG_PATH = Path("data/config.json")
CREDENTIALS_PATH = Path("data/credentials.json")


class Config:
    """Application configuration manager."""
    
    def __init__(self):
        self._config: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self):
        """Load configuration from file."""
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, 'r') as f:
                    self._config = json.load(f)
                logger.info(f"Loaded configuration from {CONFIG_PATH}")
            except Exception as e:
                logger.error(f"Failed to load config from {CONFIG_PATH}: {e}")
                self._config = {}
        else:
            logger.warning(f"Config file {CONFIG_PATH} not found, using defaults")
            self._config = {}
    
    def save_config(self):
        """Save configuration to file."""
        try:
            CONFIG_PATH.parent.mkdir(exist_ok=True)
            with open(CONFIG_PATH, 'w') as f:
                json.dump(self._config, f, indent=2)
            logger.info(f"Saved configuration to {CONFIG_PATH}")
        except Exception as e:
            logger.error(f"Failed to save config to {CONFIG_PATH}: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value."""
        self._config[key] = value
    
    def update(self, updates: Dict[str, Any]):
        """Update multiple configuration values."""
        self._config.update(updates)
    
    @property
    def google_client_id(self) -> Optional[str]:
        """Get Google OAuth client ID."""
        return self.get("google_client_id")
    
    @property
    def google_client_secret(self) -> Optional[str]:
        """Get Google OAuth client secret."""
        return self.get("google_client_secret")
    
    @property
    def port(self) -> int:
        """Get server port."""
        return self.get("port", 5000)
    
    @property
    def host(self) -> str:
        """Get server host."""
        return self.get("host", "127.0.0.1")
    
    @property
    def refresh_interval_minutes(self) -> int:
        """Get refresh interval in minutes."""
        return self.get("refresh_interval_minutes", 30)
    
    @property
    def duration_threshold_minutes(self) -> int:
        """Get duration threshold for short/long classification."""
        return self.get("duration_threshold_minutes", 15)
    
    @property
    def default_time_window_days(self) -> int:
        """Get default time window for video fetching."""
        return self.get("default_time_window_days", 7)
    
    @property
    def videos_per_page(self) -> int:
        """Get default videos per page."""
        return self.get("videos_per_page", 30)
    
    @property
    def auto_mark_watched_delay_seconds(self) -> int:
        """Get delay before auto-marking video as watched."""
        return self.get("auto_mark_watched_delay_seconds", 5)
    
    @property
    def dark_mode(self) -> bool:
        """Get dark mode preference."""
        return self.get("dark_mode", True)
    
    @property
    def credentials_configured(self) -> bool:
        """Check if Google API credentials are configured."""
        return bool(self.google_client_id and self.google_client_secret)
    
    @property
    def credentials_file_exists(self) -> bool:
        """Check if OAuth credentials file exists."""
        return CREDENTIALS_PATH.exists()


# Global config instance
config = Config()


def get_config() -> Config:
    """Get the configuration instance."""
    return config