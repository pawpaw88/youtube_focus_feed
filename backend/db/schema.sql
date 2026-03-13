-- YouTube Focus Feed Database Schema

CREATE TABLE channels (
    id TEXT PRIMARY KEY,              -- YouTube channel ID
    name TEXT NOT NULL,
    thumbnail_url TEXT,
    uploads_playlist_id TEXT NOT NULL, -- The channel's uploads playlist
    user_tags TEXT DEFAULT '[]',       -- JSON array of user-assigned subject tags
    auto_tags TEXT DEFAULT '[]',       -- JSON array of auto-suggested tags
    last_fetched_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE videos (
    id TEXT PRIMARY KEY,              -- YouTube video ID
    channel_id TEXT NOT NULL REFERENCES channels(id),
    title TEXT NOT NULL,
    description TEXT,
    thumbnail_url TEXT NOT NULL,
    published_at DATETIME NOT NULL,
    duration_seconds INTEGER NOT NULL,
    auto_tags TEXT DEFAULT '[]',       -- JSON array of auto-suggested subject tags
    user_tags TEXT DEFAULT '[]',       -- JSON array of user-confirmed/edited tags
    watched BOOLEAN DEFAULT FALSE,
    watched_at DATETIME,
    fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(id)
);

CREATE TABLE tag_definitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,         -- e.g., "bicycles", "tech", "cooking"
    keywords TEXT DEFAULT '[]',        -- JSON array of keywords for auto-matching
    color TEXT DEFAULT '#6B7280',      -- Hex color for UI pill/badge
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE app_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Indexes for performance
CREATE INDEX idx_videos_published ON videos(published_at DESC);
CREATE INDEX idx_videos_channel ON videos(channel_id);
CREATE INDEX idx_videos_watched ON videos(watched);
CREATE INDEX idx_channels_name ON channels(name);

-- Insert default app state values
INSERT INTO app_state (key, value) VALUES 
('last_visit_timestamp', ''),
('refresh_interval_minutes', '30'),
('duration_threshold_minutes', '15'),
('videos_per_page', '30'),
('auto_mark_watched_delay_seconds', '5'),
('dark_mode', 'true'),
('setup_completed', 'false');

-- Insert default tag definitions
INSERT INTO tag_definitions (name, keywords, color) VALUES
('tech', '["technology", "software", "programming", "code", "app", "development", "computer", "tech"]', '#3B82F6'),
('music', '["music", "song", "audio", "sound", "album", "track", "artist", "band"]', '#EC4899'),
('gaming', '["game", "gaming", "gameplay", "play", "stream", "gaming"]', '#10B981'),
('cooking', '["cooking", "recipe", "food", "kitchen", "cook", "meal", "ingredient"]', '#F59E0B'),
('fitness', '["fitness", "workout", "exercise", "gym", "health", "training", "sport"]', '#EF4444'),
('news', '["news", "breaking", "update", "current", "politics", "world", "report"]', '#6B7280'),
('education', '["tutorial", "learn", "education", "how to", "guide", "lesson", "teach"]', '#8B5CF6'),
('entertainment', '["entertainment", "funny", "comedy", "movie", "show", "review", "reaction"]', '#06B6D4');