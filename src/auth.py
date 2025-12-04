"""
Authentication module for GitLab Connector.
Handles user registration, login, and session management.
"""

import hashlib
import secrets
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import sqlite3

logger = logging.getLogger(__name__)


class AuthManager:
    """Manages user authentication and sessions."""

    def __init__(self, db_conn: sqlite3.Connection):
        """Initialize AuthManager with database connection.

        Args:
            db_conn: SQLite database connection
        """
        self.conn = db_conn

    def hash_password(self, password: str) -> str:
        """Hash a password using SHA-256 with salt.

        Args:
            password: Plain text password

        Returns:
            str: Hashed password in format "salt:hash"
        """
        salt = secrets.token_hex(32)
        pwd_hash = hashlib.sha256((salt + password).encode()).hexdigest()
        return f"{salt}:{pwd_hash}"

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against its hash.

        Args:
            password: Plain text password to verify
            password_hash: Stored password hash in format "salt:hash"

        Returns:
            bool: True if password matches
        """
        try:
            salt, pwd_hash = password_hash.split(':', 1)
            test_hash = hashlib.sha256((salt + password).encode()).hexdigest()
            return test_hash == pwd_hash
        except Exception as e:
            logger.error(f"Error verifying password: {e}")
            return False

    def register_user(self, username: str, email: str, password: str) -> Dict[str, Any]:
        """Register a new user.

        Args:
            username: Unique username
            email: User email address
            password: Plain text password (will be hashed)

        Returns:
            dict: User data with id, username, email

        Raises:
            ValueError: If username or email already exists
        """
        cursor = self.conn.cursor()

        # Check if username or email already exists
        cursor.execute(
            "SELECT id FROM app_users WHERE username = ? OR email = ?",
            (username, email)
        )
        if cursor.fetchone():
            raise ValueError("Username or email already exists")

        # Hash password and create user
        password_hash = self.hash_password(password)

        cursor.execute("""
            INSERT INTO app_users (username, email, password_hash)
            VALUES (?, ?, ?)
        """, (username, email, password_hash))

        self.conn.commit()
        user_id = cursor.lastrowid

        logger.info(f"User registered: {username} (ID: {user_id})")

        return {
            'id': user_id,
            'username': username,
            'email': email
        }

    def login(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate a user and create a session.

        Args:
            username: Username or email
            password: Plain text password

        Returns:
            dict: Session token and user data if successful, None otherwise
        """
        cursor = self.conn.cursor()

        # Find user by username or email
        cursor.execute("""
            SELECT id, username, email, password_hash, is_active
            FROM app_users
            WHERE (username = ? OR email = ?) AND is_active = 1
        """, (username, username))

        user = cursor.fetchone()

        if not user:
            logger.warning(f"Login failed: User not found - {username}")
            return None

        user_id, username, email, password_hash, is_active = user

        # Verify password
        if not self.verify_password(password, password_hash):
            logger.warning(f"Login failed: Invalid password - {username}")
            return None

        # Update last login time
        cursor.execute("""
            UPDATE app_users
            SET last_login_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (user_id,))

        # Create session token
        session_token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(days=7)  # 7 day session

        # Store session in database
        cursor.execute("""
            INSERT INTO sessions (token, user_id, expires_at)
            VALUES (?, ?, ?)
        """, (session_token, user_id, expires_at))

        self.conn.commit()

        logger.info(f"User logged in: {username} (ID: {user_id})")

        return {
            'token': session_token,
            'user': {
                'id': user_id,
                'username': username,
                'email': email
            }
        }

    def verify_session(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify a session token and return user data.

        Args:
            token: Session token

        Returns:
            dict: User data if session is valid, None otherwise
        """
        cursor = self.conn.cursor()

        # Get session from database with user info
        cursor.execute("""
            SELECT s.user_id, s.expires_at, u.username, u.email
            FROM sessions s
            JOIN app_users u ON s.user_id = u.id
            WHERE s.token = ? AND u.is_active = 1
        """, (token,))

        result = cursor.fetchone()

        if not result:
            return None

        user_id, expires_at_str, username, email = result

        # Parse expires_at timestamp
        expires_at = datetime.fromisoformat(expires_at_str)

        # Check if session expired
        if datetime.now() > expires_at:
            # Remove expired session
            cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))
            self.conn.commit()
            return None

        return {
            'user_id': user_id,
            'username': username,
            'email': email
        }

    def logout(self, token: str) -> bool:
        """Logout a user by invalidating their session token.

        Args:
            token: Session token

        Returns:
            bool: True if session was found and removed
        """
        cursor = self.conn.cursor()

        # Delete session from database
        cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))
        deleted = cursor.rowcount > 0

        self.conn.commit()

        if deleted:
            logger.info("User logged out successfully")
            return True
        return False

    def save_gitlab_credentials(self, user_id: int, gitlab_url: str,
                                gitlab_token: str, gitlab_groups: str = None) -> None:
        """Save GitLab credentials for a user.

        Args:
            user_id: User ID
            gitlab_url: GitLab instance URL
            gitlab_token: GitLab personal access token
            gitlab_groups: Comma-separated list of groups (optional)
        """
        cursor = self.conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO user_gitlab_credentials
            (user_id, gitlab_url, gitlab_token, gitlab_groups, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (user_id, gitlab_url, gitlab_token, gitlab_groups))

        self.conn.commit()
        logger.info(f"GitLab credentials saved for user ID: {user_id}")

    def get_gitlab_credentials(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get GitLab credentials for a user.

        Args:
            user_id: User ID

        Returns:
            dict: GitLab credentials if found, None otherwise
        """
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT gitlab_url, gitlab_token, gitlab_groups
            FROM user_gitlab_credentials
            WHERE user_id = ?
        """, (user_id,))

        row = cursor.fetchone()

        if not row:
            return None

        return {
            'gitlab_url': row[0],
            'gitlab_token': row[1],
            'gitlab_groups': row[2]
        }
