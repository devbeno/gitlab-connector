"""
FastAPI HTTP server for GitLab Connector.

Provides REST API endpoint for accessing snapshot data.
"""

import logging
import os
from pathlib import Path
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from fastapi.responses import JSONResponse

from src.database import Database
from src.cli import load_config


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="GitLab Connector API",
    description="REST API for accessing GitLab organizational data snapshots",
    version="1.0.0"
)

# API Key security
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_api_key() -> str:
    """Get API key from environment."""
    api_key = os.getenv('API_KEY')
    if not api_key:
        logger.warning("API_KEY not set in environment - API authentication disabled")
    return api_key


def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Verify API key from request header.

    Args:
        api_key: API key from X-API-Key header

    Returns:
        str: The validated API key

    Raises:
        HTTPException: If API key is missing or invalid
    """
    expected_key = get_api_key()

    # If no API key is configured, allow access (for backwards compatibility)
    if not expected_key:
        logger.warning("API authentication is disabled - no API_KEY configured")
        return None

    # Check if API key was provided
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Provide X-API-Key header."
        )

    # Verify API key matches
    if api_key != expected_key:
        logger.warning(f"Invalid API key attempt")
        raise HTTPException(
            status_code=403,
            detail="Invalid API key"
        )

    return api_key


def get_database() -> Database:
    """Get database instance from configuration."""
    config = load_config()
    db_path = config['db_path']

    # Check if database exists
    if not Path(db_path).exists():
        raise HTTPException(
            status_code=404,
            detail=f"Database not found at {db_path}. Run 'make fetch' first to create data."
        )

    return Database(db_path)


@app.get("/")
def root() -> Dict[str, Any]:
    """Root endpoint with API information."""
    return {
        "name": "GitLab Connector API",
        "version": "1.0.0",
        "endpoints": {
            "/snapshot": "Get latest GitLab snapshot data",
            "/health": "Health check endpoint"
        }
    }


@app.get("/health")
def health() -> Dict[str, Any]:
    """Health check endpoint."""
    try:
        config = load_config()
        db_path = config['db_path']
        db_exists = Path(db_path).exists()

        return {
            "status": "healthy",
            "database_exists": db_exists,
            "database_path": db_path
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@app.get("/snapshot")
def get_snapshot(api_key: str = Depends(verify_api_key)) -> JSONResponse:
    """
    Get latest GitLab snapshot (requires authentication).

    Returns complete snapshot data including:
    - Groups and subgroups
    - Projects with settings
    - Users with 2FA status
    - Group and project members
    - Protected branches
    - Statistics and metadata

    Security:
        Requires valid API key in X-API-Key header

    Returns:
        JSONResponse: Complete snapshot data

    Raises:
        HTTPException: If authentication fails, database doesn't exist, or query fails
    """
    try:
        logger.info("Fetching snapshot data...")
        db = get_database()

        try:
            snapshot = db.get_snapshot()
            logger.info(f"Snapshot retrieved successfully: {snapshot.get('statistics', {})}")

            return JSONResponse(
                content=snapshot,
                status_code=200
            )
        finally:
            db.close()

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error fetching snapshot: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch snapshot: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn

    # Load configuration
    config = load_config()

    # Run server
    uvicorn.run(
        "src.api:app",
        host="0.0.0.0",
        port=8000,
        log_level=config.get('log_level', 'INFO').lower()
    )
