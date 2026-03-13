#!/usr/bin/env python3
"""
YouTube Focus Feed - Main entry point

This script starts the YouTube Focus Feed application.
"""

import sys
import webbrowser
import time
from pathlib import Path
import asyncio
import logging

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import uvicorn
from backend.config import get_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def print_banner():
    """Print startup banner."""
    print()
    print("=" * 60)
    print("  🎥 YouTube Focus Feed")
    print("  Minimal, distraction-free YouTube subscriptions")
    print("=" * 60)
    print()


def check_requirements():
    """Check if required dependencies are installed."""
    try:
        import fastapi
        import uvicorn
        import aiosqlite
        import google.auth
        import googleapiclient
        import apscheduler
        import isodate
        return True
    except ImportError as e:
        logger.error(f"Missing required dependency: {e}")
        print(f"Missing required dependency: {e}")
        print("\nPlease install requirements:")
        print("  pip3 install -r requirements.txt")
        return False


async def wait_for_server(host, port, max_wait=10):
    """Wait for server to be ready."""
    import aiohttp
    
    url = f"http://{host}:{port}/health"
    
    for _ in range(max_wait * 2):  # Check every 0.5 seconds
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        return True
        except:
            pass
        
        await asyncio.sleep(0.5)
    
    return False


def open_browser(url):
    """Open browser to app URL."""
    try:
        webbrowser.open(url)
        logger.info(f"Opened browser to {url}")
    except Exception as e:
        logger.warning(f"Could not open browser: {e}")
        print(f"Please open your browser to: {url}")


def main():
    """Main entry point."""
    print_banner()
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Load configuration
    config = get_config()
    
    # Validate config
    host = config.host
    port = config.port
    
    print(f"Starting YouTube Focus Feed...")
    print(f"Server: http://{host}:{port}")
    
    # Check if config file exists
    if not Path("data/config.json").exists():
        print("\n⚠️  No configuration found. The setup wizard will guide you through initial setup.")
        print("   You'll need Google API credentials - see README.md for instructions.")
    
    print()
    print("Starting server...")
    
    # Start server
    try:
        # Open browser after a short delay
        async def delayed_browser_open():
            await asyncio.sleep(2)  # Give server time to start
            url = f"http://{host}:{port}"
            
            # Check if server is ready
            if await wait_for_server(host, port):
                open_browser(url)
            else:
                logger.warning("Server not ready, please open browser manually")
                print(f"Please open your browser to: {url}")
        
        # Schedule browser opening
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.create_task(delayed_browser_open())
        
        # Run server
        uvicorn.run(
            "backend.main:app",
            host=host,
            port=port,
            log_level="info",
            access_log=False,  # Reduce log noise
            loop="asyncio"
        )
        
    except KeyboardInterrupt:
        print("\n\nShutting down YouTube Focus Feed...")
        print("Goodbye! 👋")
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        print(f"Failed to start server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()