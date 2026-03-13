"""Main FastAPI application."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.database import get_database
from backend.services.youtube import get_youtube_client
from backend.services.scheduler import get_scheduler
from backend.routers import videos, channels, tags, system

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting YouTube Focus Feed...")
    
    # Initialize database
    db = await get_database()
    await db.initialize_schema()
    
    # Try to authenticate YouTube client
    youtube = await get_youtube_client()
    authenticated = await youtube.authenticate()
    if authenticated:
        logger.info("YouTube API client authenticated successfully")
        
        # Start background scheduler if authenticated
        scheduler = await get_scheduler()
        await scheduler.start()
    else:
        logger.info("YouTube API client not authenticated (setup required)")
    
    yield
    
    # Cleanup
    logger.info("Shutting down YouTube Focus Feed...")
    
    # Stop scheduler
    try:
        scheduler = await get_scheduler()
        await scheduler.stop()
    except Exception:
        pass
    
    await db.close()


# Create FastAPI app
app = FastAPI(
    title="YouTube Focus Feed",
    description="A minimal, distraction-free YouTube subscription viewer",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware (mainly for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5000", "http://127.0.0.1:5000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(videos.router, prefix="/api", tags=["videos"])
app.include_router(channels.router, prefix="/api", tags=["channels"])
app.include_router(tags.router, prefix="/api", tags=["tags"])
app.include_router(system.router, prefix="/api", tags=["system"])

# Mount static files
frontend_path = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=frontend_path), name="static")


@app.get("/", response_class=FileResponse)
async def serve_index():
    """Serve the main frontend page."""
    return FileResponse(frontend_path / "index.html")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "YouTube Focus Feed"}


@app.get("/oauth/callback")
async def oauth_callback(code: str = None, state: str = None, error: str = None):
    """Handle OAuth callback from Google."""
    from fastapi.responses import HTMLResponse
    
    if error:
        # OAuth error
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Failed</title>
        </head>
        <body>
            <h1>❌ Authorization Failed</h1>
            <p>Error: {error}</p>
            <p>You can close this window and try again.</p>
            <script>
                // Signal failure to parent window
                if (window.opener) {{
                    window.opener.postMessage({{type: 'auth_error', error: '{error}'}}, '*');
                }}
                setTimeout(() => window.close(), 3000);
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=400)
    
    if not code:
        # Missing authorization code
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Failed</title>
        </head>
        <body>
            <h1>❌ Authorization Failed</h1>
            <p>No authorization code received.</p>
            <p>You can close this window and try again.</p>
            <script>
                if (window.opener) {
                    window.opener.postMessage({type: 'auth_error', error: 'No authorization code'}, '*');
                }
                setTimeout(() => window.close(), 3000);
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=400)
    
    try:
        # Process the authorization code
        youtube = await get_youtube_client()
        youtube.exchange_auth_code(code)
        
        # Try to authenticate to verify it worked
        authenticated = await youtube.authenticate()
        if not authenticated:
            raise Exception("Failed to authenticate after OAuth")
        
        # Success
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Complete</title>
        </head>
        <body>
            <h1>✅ Authorization Complete</h1>
            <p>Successfully connected to YouTube!</p>
            <p>You can close this window now.</p>
            <script>
                // Signal success to parent window
                if (window.opener) {
                    window.opener.postMessage({type: 'auth_success'}, '*');
                }
                setTimeout(() => window.close(), 2000);
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        error_msg = str(e).replace("'", "\\'")  # Escape single quotes for JavaScript
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Failed</title>
        </head>
        <body>
            <h1>❌ Authorization Failed</h1>
            <p>Error processing authorization: {error_msg}</p>
            <p>You can close this window and try again.</p>
            <script>
                if (window.opener) {{
                    window.opener.postMessage({{type: 'auth_error', error: '{error_msg}'}}, '*');
                }}
                setTimeout(() => window.close(), 3000);
            </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=500)


if __name__ == "__main__":
    import uvicorn
    from backend.config import get_config
    
    config = get_config()
    uvicorn.run(
        "backend.main:app",
        host=config.host,
        port=config.port,
        reload=True
    )