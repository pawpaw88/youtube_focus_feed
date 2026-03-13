# YouTube Focus Feed

A minimal, distraction-free YouTube subscription viewer that displays only the latest videos from your chosen creators.

## Features

- **Distraction-free**: Only shows videos from your subscriptions - no recommendations, trending, or algorithmic content
- **Auto-tagging**: Automatically categorizes videos by subject using keyword matching
- **Watch tracking**: Keeps track of what you've watched across sessions
- **Local-first**: Runs entirely on your machine with no hosted backend required
- **Clean UI**: Minimal, quiet interface focused on your content

## Quick Start

1. **Clone and install**:
   ```bash
   git clone <repo-url>
   cd youtube-focus-feed
   pip3 install -r requirements.txt
   ```

2. **Run the application**:
   ```bash
   python3 run.py
   ```
   
   Or use the convenience script:
   ```bash
   ./start.sh
   ```
   
   The app will open at http://127.0.0.1:5000 and guide you through first-time setup.

3. **Complete setup**: The setup wizard will walk you through:
   - Creating Google API credentials
   - Connecting your YouTube account  
   - Syncing your subscriptions
   - Configuring auto-tagging

## Google API Setup

1. Visit [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Go to "APIs & Services" → "Library"
4. Search for and enable "YouTube Data API v3"
5. Go to "APIs & Services" → "Credentials"
6. Click "Create Credentials" → "OAuth 2.0 Client IDs"
7. Choose "Desktop application" as the application type
8. Copy the Client ID and Client Secret to your `data/config.json` file

## Usage

- **Filter by duration**: Toggle between All, Short (<15min), or Long (≥15min) videos
- **Filter by tags**: Click tag pills to filter by subject matter
- **Mark as watched**: Videos auto-mark as watched when played, or click the checkmark manually
- **Add tags**: Click "+ add tag" on any video to categorize it
- **Refresh**: Click refresh to manually check for new videos, or wait for automatic refresh (every 30min by default)

## Configuration

Edit `data/config.json` to customize:

- `refresh_interval_minutes`: How often to check for new videos (default: 30)
- `duration_threshold_minutes`: What counts as "short" vs "long" video (default: 15)
- `videos_per_page`: How many videos to show per page (default: 30)

## Data Storage

All data is stored locally in `data/feed.db` (SQLite). Your watch history, tags, and settings persist across sessions.

## API Quota

The app uses the YouTube Data API v3 with a default quota of 10,000 units/day. With ~20 subscriptions and 4 refreshes per hour, typical daily usage is around 3,000 units - well within the free tier limits.