"""
Tests for authentication module.
"""

import pytest
import sqlite3
from src.auth import AuthManager
from src.database import Database


@pytest.fixture
def auth_manager(tmp_path):
    """Create AuthManager with temporary database."""
    db_path = tmp_path / "test_auth.db"
    db = Database(str(db_path))
    auth_mgr = AuthManager(db.conn)
    yield auth_mgr
    db.close()


class TestPasswordHashing:
    """Tests for password hashing functionality."""

    def test_hash_password(self, auth_manager):
        """Test password hashing creates unique hashes."""
        password = "testpassword123"
        hash1 = auth_manager.hash_password(password)
        hash2 = auth_manager.hash_password(password)

        # Hashes should be different (due to random salt)
        assert hash1 != hash2
        assert ':' in hash1  # Should contain salt:hash format

    def test_verify_password_correct(self, auth_manager):
        """Test password verification with correct password."""
        password = "testpassword123"
        password_hash = auth_manager.hash_password(password)

        assert auth_manager.verify_password(password, password_hash) is True

    def test_verify_password_incorrect(self, auth_manager):
        """Test password verification with incorrect password."""
        password = "testpassword123"
        password_hash = auth_manager.hash_password(password)

        assert auth_manager.verify_password("wrongpassword", password_hash) is False

    def test_verify_password_invalid_format(self, auth_manager):
        """Test password verification with invalid hash format."""
        assert auth_manager.verify_password("password", "invalid") is False


class TestUserRegistration:
    """Tests for user registration."""

    def test_register_user_success(self, auth_manager):
        """Test successful user registration."""
        user = auth_manager.register_user("testuser", "test@example.com", "password123")

        assert user['id'] > 0
        assert user['username'] == "testuser"
        assert user['email'] == "test@example.com"

    def test_register_duplicate_username(self, auth_manager):
        """Test registration fails with duplicate username."""
        auth_manager.register_user("testuser", "test1@example.com", "password123")

        with pytest.raises(ValueError, match="Username or email already exists"):
            auth_manager.register_user("testuser", "test2@example.com", "password456")

    def test_register_duplicate_email(self, auth_manager):
        """Test registration fails with duplicate email."""
        auth_manager.register_user("testuser1", "test@example.com", "password123")

        with pytest.raises(ValueError, match="Username or email already exists"):
            auth_manager.register_user("testuser2", "test@example.com", "password456")


class TestUserLogin:
    """Tests for user login."""

    def test_login_success_with_username(self, auth_manager):
        """Test successful login with username."""
        auth_manager.register_user("testuser", "test@example.com", "password123")

        result = auth_manager.login("testuser", "password123")

        assert result is not None
        assert 'token' in result
        assert 'user' in result
        assert result['user']['username'] == "testuser"
        assert result['user']['email'] == "test@example.com"

    def test_login_success_with_email(self, auth_manager):
        """Test successful login with email."""
        auth_manager.register_user("testuser", "test@example.com", "password123")

        result = auth_manager.login("test@example.com", "password123")

        assert result is not None
        assert result['user']['username'] == "testuser"

    def test_login_wrong_password(self, auth_manager):
        """Test login fails with wrong password."""
        auth_manager.register_user("testuser", "test@example.com", "password123")

        result = auth_manager.login("testuser", "wrongpassword")

        assert result is None

    def test_login_nonexistent_user(self, auth_manager):
        """Test login fails with nonexistent user."""
        result = auth_manager.login("nonexistent", "password123")

        assert result is None


class TestSessionManagement:
    """Tests for session management."""

    def test_verify_session_valid(self, auth_manager):
        """Test session verification with valid token."""
        auth_manager.register_user("testuser", "test@example.com", "password123")
        login_result = auth_manager.login("testuser", "password123")
        token = login_result['token']

        user = auth_manager.verify_session(token)

        assert user is not None
        assert user['user_id'] > 0
        assert user['username'] == "testuser"

    def test_verify_session_invalid_token(self, auth_manager):
        """Test session verification with invalid token."""
        user = auth_manager.verify_session("invalid-token")

        assert user is None

    def test_logout(self, auth_manager):
        """Test logout removes session."""
        auth_manager.register_user("testuser", "test@example.com", "password123")
        login_result = auth_manager.login("testuser", "password123")
        token = login_result['token']

        # Session should be valid before logout
        assert auth_manager.verify_session(token) is not None

        # Logout
        assert auth_manager.logout(token) is True

        # Session should be invalid after logout
        assert auth_manager.verify_session(token) is None

    def test_logout_invalid_token(self, auth_manager):
        """Test logout with invalid token."""
        assert auth_manager.logout("invalid-token") is False


class TestGitLabCredentials:
    """Tests for GitLab credentials management."""

    def test_save_credentials(self, auth_manager):
        """Test saving GitLab credentials."""
        user = auth_manager.register_user("testuser", "test@example.com", "password123")

        auth_manager.save_gitlab_credentials(
            user['id'],
            "https://gitlab.com",
            "glpat-test123",
            "group1,group2"
        )

        # Should not raise exception

    def test_get_credentials_exists(self, auth_manager):
        """Test getting GitLab credentials that exist."""
        user = auth_manager.register_user("testuser", "test@example.com", "password123")
        auth_manager.save_gitlab_credentials(
            user['id'],
            "https://gitlab.example.com",
            "glpat-test123",
            "group1,group2"
        )

        creds = auth_manager.get_gitlab_credentials(user['id'])

        assert creds is not None
        assert creds['gitlab_url'] == "https://gitlab.example.com"
        assert creds['gitlab_token'] == "glpat-test123"
        assert creds['gitlab_groups'] == "group1,group2"

    def test_get_credentials_not_found(self, auth_manager):
        """Test getting GitLab credentials that don't exist."""
        creds = auth_manager.get_gitlab_credentials(999)

        assert creds is None

    def test_update_credentials(self, auth_manager):
        """Test updating existing GitLab credentials."""
        user = auth_manager.register_user("testuser", "test@example.com", "password123")
        auth_manager.save_gitlab_credentials(
            user['id'],
            "https://gitlab.com",
            "glpat-old",
            "oldgroup"
        )

        # Update credentials
        auth_manager.save_gitlab_credentials(
            user['id'],
            "https://gitlab.new.com",
            "glpat-new",
            "newgroup"
        )

        creds = auth_manager.get_gitlab_credentials(user['id'])

        assert creds['gitlab_url'] == "https://gitlab.new.com"
        assert creds['gitlab_token'] == "glpat-new"
        assert creds['gitlab_groups'] == "newgroup"
