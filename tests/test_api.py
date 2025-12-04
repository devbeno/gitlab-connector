"""
Tests for API module.
"""

import pytest
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient
from pathlib import Path
import src.database


@pytest.fixture
def test_db_and_user(monkeypatch):
    """Fixture that provides test database and authenticated user."""
    from src.database import Database

    # Create temp database file
    with tempfile.NamedTemporaryFile(delete=False) as f:
        db_path = f.name

    # Initialize database with schema
    db = Database(db_path)
    db.close()

    # Mock load_config at the source module level
    mock_config = {
        'db_path': db_path,
        'log_level': 'INFO'
    }
    monkeypatch.setattr('src.cli.load_config', lambda: mock_config)
    monkeypatch.setattr('src.api.load_config', lambda: mock_config)

    # Return helper object
    yield {
        'db_path': db_path,
        'get_auth_token': lambda: _create_test_user_and_login(db_path)
    }

    # Cleanup
    os.unlink(db_path)


def _create_test_user_and_login(db_path):
    """Helper to create test user and return auth token."""
    from src.database import Database
    from src.auth import AuthManager

    db = Database(db_path)
    auth_mgr = AuthManager(db.conn)

    # Register user
    try:
        auth_mgr.register_user("testuser", "test@example.com", "password123")
    except ValueError:
        pass  # User already exists

    # Login
    result = auth_mgr.login("testuser", "password123")
    token = result['token']

    db.close()
    return token


class TestAPI:
    """Test FastAPI endpoints."""

    @patch('src.api.load_config')
    def test_root_endpoint(self, mock_load_config):
        """Test root endpoint returns API information."""
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        from src.api import app
        client = TestClient(app)

        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert 'name' in data
        assert 'version' in data
        assert 'endpoints' in data
        assert '/snapshot' in data['endpoints']

    @patch('src.api.load_config')
    @patch('src.api.Path')
    def test_health_endpoint_healthy(self, mock_path, mock_load_config):
        """Test health endpoint when database exists."""
        mock_load_config.return_value = {
            'db_path': '/tmp/test.db',
            'log_level': 'INFO'
        }

        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = True
        mock_path.return_value = mock_path_instance

        from src.api import app
        client = TestClient(app)

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['database_exists'] is True

    @patch('src.api.load_config')
    @patch('src.api.Path')
    def test_health_endpoint_no_database(self, mock_path, mock_load_config):
        """Test health endpoint when database doesn't exist."""
        mock_load_config.return_value = {
            'db_path': '/nonexistent/test.db',
            'log_level': 'INFO'
        }

        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = False
        mock_path.return_value = mock_path_instance

        from src.api import app
        client = TestClient(app)

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['database_exists'] is False

    def test_snapshot_endpoint_success(self, test_db_and_user):
        """Test successful snapshot retrieval with session auth."""
        from src.api import app
        client = TestClient(app)

        # Get auth token
        token = test_db_and_user['get_auth_token']()

        # Mock the get_snapshot method to return test data
        snapshot_data = {
            'snapshot_time': '2023-01-01T00:00:00',
            'groups': [{'id': 1, 'name': 'test-group'}],
            'projects': [{'id': 2, 'name': 'test-project'}],
            'users': [{'id': 3, 'username': 'testuser'}],
            'statistics': {
                'total_groups': 1,
                'total_projects': 1,
                'total_users': 1
            }
        }

        with patch('src.database.Database.get_snapshot', return_value=snapshot_data):
            response = client.get("/snapshot", headers={
                "Authorization": f"Bearer {token}"
            })

            assert response.status_code == 200
            data = response.json()
            assert 'snapshot_time' in data
            assert 'groups' in data
            assert 'projects' in data
            assert 'users' in data
            assert 'statistics' in data
            assert data['statistics']['total_groups'] == 1

    def test_snapshot_endpoint_no_auth(self):
        """Test snapshot endpoint without authentication."""
        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        assert response.status_code == 401
        data = response.json()
        assert 'detail' in data

    def test_snapshot_endpoint_database_error(self, test_db_and_user):
        """Test snapshot endpoint when database query fails."""
        from src.api import app
        client = TestClient(app)

        # Get auth token
        token = test_db_and_user['get_auth_token']()

        # Mock get_snapshot to raise an exception
        with patch('src.database.Database.get_snapshot', side_effect=Exception('Database error')):
            response = client.get("/snapshot", headers={
                "Authorization": f"Bearer {token}"
            })

            assert response.status_code == 500
            data = response.json()
            assert 'detail' in data
            assert 'Failed to fetch snapshot' in data['detail']

    def test_snapshot_with_mocked_data(self, test_db_and_user):
        """Test snapshot endpoint with mocked snapshot data."""
        from src.api import app
        client = TestClient(app)

        # Get auth token
        token = test_db_and_user['get_auth_token']()

        # Mock get_snapshot to return test data
        with patch('src.database.Database.get_snapshot', return_value={'test': 'data'}):
            response = client.get("/snapshot", headers={
                "Authorization": f"Bearer {token}"
            })

            # Verify successful response
            assert response.status_code == 200
            assert response.json() == {'test': 'data'}

    @patch('src.api.load_config')
    def test_health_endpoint_exception_handling(self, mock_load_config):
        """Test health endpoint handles exceptions gracefully."""
        mock_load_config.side_effect = Exception('Config error')

        from src.api import app
        client = TestClient(app)

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'unhealthy'
        assert 'error' in data

    def test_snapshot_with_valid_session(self, test_db_and_user):
        """Test snapshot with valid session token."""
        from src.api import app
        client = TestClient(app)

        # Get auth token
        token = test_db_and_user['get_auth_token']()

        # Mock get_snapshot to return test data
        with patch('src.database.Database.get_snapshot', return_value={'test': 'data'}):
            response = client.get("/snapshot", headers={
                "Authorization": f"Bearer {token}"
            })

            assert response.status_code == 200
            data = response.json()
            assert data == {'test': 'data'}

    def test_snapshot_with_invalid_session(self, test_db_and_user):
        """Test snapshot with invalid session token."""
        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot", headers={
            "Authorization": "Bearer invalid-token"
        })

        assert response.status_code == 401
        data = response.json()
        assert 'detail' in data

    def test_snapshot_without_session(self):
        """Test snapshot without session token."""
        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        assert response.status_code == 401
        data = response.json()
        assert 'detail' in data

class TestAuthenticationEndpoints:
    """Test authentication API endpoints."""

    def test_register_success(self, test_db_and_user):
        """Test successful user registration."""
        from src.api import app
        client = TestClient(app)

        response = client.post("/auth/register", json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "password123"
        })

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert 'user' in data
        assert data['user']['username'] == "newuser"

    def test_register_duplicate_username(self, test_db_and_user):
        """Test registration with duplicate username."""
        from src.api import app
        client = TestClient(app)

        # First registration
        client.post("/auth/register", json={
            "username": "dupuser",
            "email": "dup1@example.com",
            "password": "password123"
        })

        # Duplicate registration
        response = client.post("/auth/register", json={
            "username": "dupuser",
            "email": "dup2@example.com",
            "password": "password456"
        })

        assert response.status_code == 400
        assert "already exists" in response.json()['detail']

    def test_login_success(self, test_db_and_user):
        """Test successful login."""
        from src.api import app
        client = TestClient(app)

        # Register user first
        client.post("/auth/register", json={
            "username": "loginuser",
            "email": "login@example.com",
            "password": "password123"
        })

        # Login
        response = client.post("/auth/login", json={
            "username": "loginuser",
            "password": "password123"
        })

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert 'token' in data
        assert 'user' in data

    def test_login_invalid_credentials(self, test_db_and_user):
        """Test login with invalid credentials."""
        from src.api import app
        client = TestClient(app)

        response = client.post("/auth/login", json={
            "username": "nonexistent",
            "password": "wrongpassword"
        })

        assert response.status_code == 401
        assert "Invalid username or password" in response.json()['detail']

    def test_get_current_user(self, test_db_and_user):
        """Test getting current user info."""
        from src.api import app
        client = TestClient(app)

        # Register and login
        client.post("/auth/register", json={
            "username": "currentuser",
            "email": "current@example.com",
            "password": "password123"
        })
        login_response = client.post("/auth/login", json={
            "username": "currentuser",
            "password": "password123"
        })
        token = login_response.json()['token']

        # Get current user
        response = client.get("/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert data['user']['username'] == "currentuser"

    def test_get_current_user_unauthorized(self):
        """Test getting current user without authentication."""
        from src.api import app
        client = TestClient(app)

        response = client.get("/auth/me")

        assert response.status_code == 401

    def test_save_credentials(self, test_db_and_user):
        """Test saving GitLab credentials."""
        from src.api import app
        client = TestClient(app)

        # Register and login
        client.post("/auth/register", json={
            "username": "creduser",
            "email": "cred@example.com",
            "password": "password123"
        })
        login_response = client.post("/auth/login", json={
            "username": "creduser",
            "password": "password123"
        })
        token = login_response.json()['token']

        # Save credentials
        response = client.post("/credentials",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "gitlab_url": "https://gitlab.com",
                "gitlab_token": "glpat-test123",
                "gitlab_groups": "group1,group2"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True

    def test_get_credentials(self, test_db_and_user):
        """Test getting GitLab credentials."""
        from src.api import app
        client = TestClient(app)

        # Register, login, and save credentials
        client.post("/auth/register", json={
            "username": "getcreduser",
            "email": "getcred@example.com",
            "password": "password123"
        })
        login_response = client.post("/auth/login", json={
            "username": "getcreduser",
            "password": "password123"
        })
        token = login_response.json()['token']

        client.post("/credentials",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "gitlab_url": "https://gitlab.com",
                "gitlab_token": "glpat-test123",
                "gitlab_groups": "group1"
            }
        )

        # Get credentials
        response = client.get("/credentials", headers={
            "Authorization": f"Bearer {token}"
        })

        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert 'credentials' in data
        assert data['credentials']['gitlab_token'] == "glpat-test123"

    def test_logout(self, test_db_and_user):
        """Test logout."""
        from src.api import app
        client = TestClient(app)

        # Register and login
        client.post("/auth/register", json={
            "username": "logoutuser",
            "email": "logout@example.com",
            "password": "password123"
        })
        login_response = client.post("/auth/login", json={
            "username": "logoutuser",
            "password": "password123"
        })
        token = login_response.json()['token']

        # Logout
        response = client.post("/auth/logout", headers={
            "Authorization": f"Bearer {token}"
        })

        assert response.status_code == 200
        assert response.json()['success'] is True

        # Try to use token after logout - should fail
        response = client.get("/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 401
