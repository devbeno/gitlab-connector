"""
FastAPI HTTP server for GitLab Connector.

Provides REST API endpoint for accessing snapshot data.
"""

import logging
import os
from pathlib import Path
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Security, Depends, Header, Cookie
from fastapi.security import APIKeyHeader
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr

from src.database import Database
from src.auth import AuthManager
from src.connector import GitLabConnector
from src.gitlab_client import GitLabClient
from src.cli import load_config
import os
import logging as log_module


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

# Add CORS middleware
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Key security
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Pydantic models for request/response validation
class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class CredentialsRequest(BaseModel):
    gitlab_url: str = "https://gitlab.com"
    gitlab_token: str
    gitlab_groups: str = None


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
        # Create database if it doesn't exist
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    return Database(db_path)


def get_auth_manager():
    """
    Get AuthManager instance with automatic cleanup.

    This is a FastAPI dependency that yields the AuthManager and
    automatically closes the database connection when the request is done.
    """
    db = get_database()
    try:
        yield AuthManager(db.conn)
    finally:
        db.close()


def verify_session(authorization: str = Header(None)) -> Dict[str, Any]:
    """
    Verify session token from Authorization header.

    Args:
        authorization: Authorization header (Bearer token)

    Returns:
        dict: User data from session

    Raises:
        HTTPException: If session is invalid
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid authorization header"
        )

    token = authorization.split(" ")[1]

    # Create a new database connection just for verification
    db = get_database()
    try:
        auth_mgr = AuthManager(db.conn)
        user = auth_mgr.verify_session(token)

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session"
            )

        return user
    finally:
        db.close()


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
def get_snapshot(user: Dict[str, Any] = Depends(verify_session)) -> JSONResponse:
    """
    Get latest GitLab snapshot for authenticated user.

    Returns complete snapshot data including:
    - Groups and subgroups
    - Projects with settings
    - Users with 2FA status
    - Group and project members
    - Protected branches
    - Statistics and metadata

    Security:
        Requires valid session token (Bearer token)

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


# Authentication endpoints

@app.post("/auth/register")
def register(
    request: RegisterRequest,
    auth_mgr: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """
    Register a new user.

    Args:
        request: Registration data (username, email, password)
        auth_mgr: AuthManager instance from dependency injection

    Returns:
        dict: User data (id, username, email)

    Raises:
        HTTPException: If username or email already exists
    """
    try:
        user = auth_mgr.register_user(
            request.username,
            request.email,
            request.password
        )
        logger.info(f"New user registered: {user['username']}")
        return {
            "success": True,
            "message": "User registered successfully",
            "user": user
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail="Registration failed")


@app.post("/auth/login")
def login(
    request: LoginRequest,
    auth_mgr: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """
    Login a user and create a session.

    Args:
        request: Login data (username, password)
        auth_mgr: AuthManager instance from dependency injection

    Returns:
        dict: Session token and user data

    Raises:
        HTTPException: If credentials are invalid
    """
    try:
        result = auth_mgr.login(request.username, request.password)

        if not result:
            raise HTTPException(
                status_code=401,
                detail="Invalid username or password"
            )

        return {
            "success": True,
            "message": "Login successful",
            "token": result['token'],
            "user": result['user']
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Login failed")


@app.post("/auth/logout")
def logout(
    user: Dict[str, Any] = Depends(verify_session),
    authorization: str = Header(None),
    auth_mgr: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """
    Logout a user and invalidate their session.

    Args:
        user: Current user from session
        authorization: Authorization header
        auth_mgr: AuthManager instance from dependency injection

    Returns:
        dict: Success message
    """
    try:
        token = authorization.split(" ")[1]
        auth_mgr.logout(token)

        return {
            "success": True,
            "message": "Logged out successfully"
        }
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(status_code=500, detail="Logout failed")


@app.get("/auth/me")
def get_current_user(user: Dict[str, Any] = Depends(verify_session)) -> Dict[str, Any]:
    """
    Get current logged-in user information.

    Args:
        user: Current user from session

    Returns:
        dict: User data
    """
    return {
        "success": True,
        "user": {
            "id": user['user_id'],
            "username": user['username'],
            "email": user['email']
        }
    }


# Credentials management endpoints

@app.post("/credentials")
def save_credentials(
    request: CredentialsRequest,
    user: Dict[str, Any] = Depends(verify_session),
    auth_mgr: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """
    Save GitLab credentials for the current user.

    Args:
        request: GitLab credentials (url, token, groups)
        user: Current user from session
        auth_mgr: AuthManager instance from dependency injection

    Returns:
        dict: Success message
    """
    try:
        auth_mgr.save_gitlab_credentials(
            user['user_id'],
            request.gitlab_url,
            request.gitlab_token,
            request.gitlab_groups
        )

        return {
            "success": True,
            "message": "Credentials saved successfully"
        }
    except Exception as e:
        logger.error(f"Error saving credentials: {e}")
        raise HTTPException(status_code=500, detail="Failed to save credentials")


@app.get("/credentials")
def get_credentials(
    user: Dict[str, Any] = Depends(verify_session),
    auth_mgr: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """
    Get GitLab credentials for the current user.

    Args:
        user: Current user from session
        auth_mgr: AuthManager instance from dependency injection

    Returns:
        dict: GitLab credentials
    """
    try:
        credentials = auth_mgr.get_gitlab_credentials(user['user_id'])

        if not credentials:
            raise HTTPException(
                status_code=404,
                detail="No credentials found. Please configure your GitLab credentials first."
            )

        return {
            "success": True,
            "credentials": credentials
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching credentials: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch credentials")


@app.post("/fetch")
def fetch_gitlab_data(
    user: Dict[str, Any] = Depends(verify_session),
    auth_mgr: AuthManager = Depends(get_auth_manager)
) -> Dict[str, Any]:
    """
    Fetch GitLab data using current user's credentials.

    Args:
        user: Current user from session
        auth_mgr: AuthManager instance

    Returns:
        dict: Success message with fetch statistics

    Raises:
        HTTPException: If credentials not found or fetch fails
    """
    try:
        # Get user's GitLab credentials
        credentials = auth_mgr.get_gitlab_credentials(user['user_id'])

        if not credentials:
            raise HTTPException(
                status_code=404,
                detail="No GitLab credentials configured. Please configure your credentials first."
            )

        # Get database path from config
        config = load_config()
        db_path = config['db_path']

        # Create connector with user's credentials
        connector = GitLabConnector(
            gitlab_url=credentials['gitlab_url'],
            private_token=credentials['gitlab_token'],
            db_path=db_path
        )

        # Parse groups if specified
        groups_to_fetch = None
        if credentials.get('gitlab_groups'):
            groups_to_fetch = [g.strip() for g in credentials['gitlab_groups'].split(',') if g.strip()]

        # Fetch all data
        logger.info(f"Fetching GitLab data for user {user['username']}...")
        result = connector.fetch_and_store_all(groups_to_fetch)

        logger.info(f"Data fetch completed: {result}")

        return {
            "success": True,
            "message": "GitLab data fetched successfully",
            "statistics": result.get('statistics', {})
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching GitLab data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch GitLab data: {str(e)}"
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
