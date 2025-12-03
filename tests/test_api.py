"""
Tests for API module.
"""

import pytest
import os
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient
from pathlib import Path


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

    @patch('src.api.Database')
    @patch('src.api.load_config')
    @patch('src.api.Path')
    @patch.dict(os.environ, {'API_KEY': ''})
    def test_snapshot_endpoint_success(self, mock_path, mock_load_config, mock_db_class):
        """Test successful snapshot retrieval (no auth)."""
        # Mock configuration
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock Path.exists to return True
        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = True
        mock_path.return_value = mock_path_instance

        # Mock database
        mock_db = Mock()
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
        mock_db.get_snapshot.return_value = snapshot_data
        mock_db_class.return_value = mock_db

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        assert response.status_code == 200
        data = response.json()
        assert 'snapshot_time' in data
        assert 'groups' in data
        assert 'projects' in data
        assert 'users' in data
        assert 'statistics' in data
        assert data['statistics']['total_groups'] == 1

    @patch('src.api.load_config')
    @patch('src.api.Path')
    def test_snapshot_endpoint_no_database(self, mock_path, mock_load_config):
        """Test snapshot endpoint when database doesn't exist."""
        mock_load_config.return_value = {
            'db_path': '/nonexistent/test.db',
            'log_level': 'INFO'
        }

        # Mock Path.exists to return False
        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = False
        mock_path.return_value = mock_path_instance

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        assert response.status_code == 404
        data = response.json()
        assert 'detail' in data
        assert 'Database not found' in data['detail']

    @patch('src.api.Database')
    @patch('src.api.load_config')
    @patch('src.api.Path')
    def test_snapshot_endpoint_database_error(self, mock_path, mock_load_config, mock_db_class):
        """Test snapshot endpoint when database query fails."""
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock Path.exists to return True
        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = True
        mock_path.return_value = mock_path_instance

        # Mock database with error
        mock_db = Mock()
        mock_db.get_snapshot.side_effect = Exception('Database error')
        mock_db_class.return_value = mock_db

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        assert response.status_code == 500
        data = response.json()
        assert 'detail' in data
        assert 'Failed to fetch snapshot' in data['detail']

    @patch('src.api.Database')
    @patch('src.api.load_config')
    @patch('src.api.Path')
    def test_snapshot_closes_database(self, mock_path, mock_load_config, mock_db_class):
        """Test that snapshot endpoint closes database connection."""
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = True
        mock_path.return_value = mock_path_instance

        mock_db = Mock()
        mock_db.get_snapshot.return_value = {'test': 'data'}
        mock_db_class.return_value = mock_db

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        # Verify database was closed
        mock_db.close.assert_called_once()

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

    @patch('src.api.Database')
    @patch('src.api.load_config')
    @patch('src.api.Path')
    @patch.dict(os.environ, {'API_KEY': 'test-secret-key'})
    def test_snapshot_with_valid_api_key(self, mock_path, mock_load_config, mock_db_class):
        """Test snapshot with valid API key."""
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = True
        mock_path.return_value = mock_path_instance

        mock_db = Mock()
        mock_db.get_snapshot.return_value = {'test': 'data'}
        mock_db_class.return_value = mock_db

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot", headers={"X-API-Key": "test-secret-key"})

        assert response.status_code == 200
        data = response.json()
        assert data == {'test': 'data'}

    @patch('src.api.load_config')
    @patch.dict(os.environ, {'API_KEY': 'test-secret-key'})
    def test_snapshot_with_invalid_api_key(self, mock_load_config):
        """Test snapshot with invalid API key."""
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot", headers={"X-API-Key": "wrong-key"})

        assert response.status_code == 403
        data = response.json()
        assert 'Invalid API key' in data['detail']

    @patch('src.api.load_config')
    @patch.dict(os.environ, {'API_KEY': 'test-secret-key'})
    def test_snapshot_without_api_key(self, mock_load_config):
        """Test snapshot without API key when auth is required."""
        mock_load_config.return_value = {
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        from src.api import app
        client = TestClient(app)

        response = client.get("/snapshot")

        assert response.status_code == 401
        data = response.json()
        assert 'Missing API key' in data['detail']
