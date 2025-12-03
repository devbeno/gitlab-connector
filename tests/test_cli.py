"""
Tests for CLI module.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from io import StringIO
import sys
import json


class TestCLI:
    """Test CLI commands."""

    @patch('src.cli.GitLabConnector')
    @patch('src.cli.load_config')
    def test_cmd_fetch_success(self, mock_load_config, mock_connector_class, capsys, monkeypatch):
        """Test successful fetch command."""
        # Mock configuration
        mock_load_config.return_value = {
            'gitlab_token': 'test-token',
            'gitlab_url': 'https://gitlab.com',
            'gitlab_groups': ['test-group'],
            'gitlab_fetch_all': False,
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock connector
        mock_connector = Mock()
        mock_connector_class.return_value = mock_connector

        mock_connector.test_connection.return_value = {
            'authenticated': True,
            'username': 'testuser',
            'name': 'Test User'
        }

        mock_connector.fetch_and_store_all.return_value = {
            'status': 'success',
            'duration_seconds': 10.5,
            'groups_fetched': 1,
            'projects_fetched': 5,
            'users_fetched': 3,
            'group_members_fetched': 2,
            'project_members_fetched': 4,
            'protected_branches_fetched': 2
        }

        # Mock args
        mock_args = Mock()
        mock_args.func = None

        # Import and run
        from src.cli import cmd_fetch

        # Should not raise exception
        cmd_fetch(mock_args)

        # Verify connector was called
        mock_connector.test_connection.assert_called_once()
        mock_connector.fetch_and_store_all.assert_called_once()

    @patch('src.database.Database')
    @patch('src.cli.load_config')
    @patch('src.cli.Path')
    def test_cmd_snapshot_json_format(self, mock_path, mock_load_config, mock_db_class, capsys):
        """Test snapshot command with JSON format."""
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
        mock_db_class.return_value = mock_db

        snapshot_data = {
            'snapshot_time': '2023-01-01T00:00:00',
            'groups': [{'id': 1, 'name': 'test'}],
            'projects': [],
            'users': [],
            'statistics': {'total_groups': 1}
        }
        mock_db.get_snapshot.return_value = snapshot_data

        # Mock args
        mock_args = Mock()
        mock_args.format = 'json'

        # Import and run
        from src.cli import cmd_snapshot

        # Capture output
        cmd_snapshot(mock_args)
        captured = capsys.readouterr()

        # Verify JSON was printed
        assert 'snapshot_time' in captured.out
        assert 'test' in captured.out

    @patch('src.cli.load_config')
    @patch('src.cli.Path')
    def test_cmd_snapshot_database_not_found(self, mock_path, mock_load_config, capsys):
        """Test snapshot when database doesn't exist."""
        # Mock configuration
        mock_load_config.return_value = {
            'db_path': '/nonexistent/path.db',
            'log_level': 'INFO'
        }

        # Mock Path.exists to return False
        mock_path_instance = Mock()
        mock_path_instance.exists.return_value = False
        mock_path.return_value = mock_path_instance

        # Mock args
        mock_args = Mock()
        mock_args.format = 'summary'

        # Import and run
        from src.cli import cmd_snapshot

        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            cmd_snapshot(mock_args)

        assert exc_info.value.code == 1

    @patch('src.gitlab_client.GitLabClient')
    @patch('src.cli.load_config')
    def test_cmd_test_success(self, mock_load_config, mock_client_class):
        """Test connection test command."""
        # Mock configuration
        mock_load_config.return_value = {
            'gitlab_token': 'test-token',
            'gitlab_url': 'https://gitlab.com',
            'gitlab_groups': ['test-group'],
            'gitlab_fetch_all': False,
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock client
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_client.test_connection.return_value = {
            'authenticated': True,
            'username': 'testuser',
            'name': 'Test User',
            'email': 'test@example.com',
            'is_admin': False,
            'gitlab_url': 'https://gitlab.com'
        }

        # Mock args
        mock_args = Mock()

        # Import and run
        from src.cli import cmd_test

        # Should not raise exception
        cmd_test(mock_args)

        # Verify client was called
        mock_client.test_connection.assert_called_once()

    @patch('src.gitlab_client.GitLabClient')
    @patch('src.cli.load_config')
    def test_cmd_test_failure(self, mock_load_config, mock_client_class):
        """Test connection test when authentication fails."""
        # Mock configuration
        mock_load_config.return_value = {
            'gitlab_token': 'invalid-token',
            'gitlab_url': 'https://gitlab.com',
            'gitlab_groups': [],
            'gitlab_fetch_all': True,
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock client
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_client.test_connection.return_value = {
            'authenticated': False,
            'error': 'Invalid token'
        }

        # Mock args
        mock_args = Mock()

        # Import and run
        from src.cli import cmd_test

        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            cmd_test(mock_args)

        assert exc_info.value.code == 1

    def test_load_config_from_env(self, monkeypatch):
        """Test loading configuration from environment variables."""
        # Set environment variables
        monkeypatch.setenv('GITLAB_TOKEN', 'test-token')
        monkeypatch.setenv('GITLAB_URL', 'https://gitlab.com')
        monkeypatch.setenv('GITLAB_GROUPS', 'group1,group2')
        monkeypatch.setenv('GITLAB_FETCH_ALL_GROUPS', 'true')
        monkeypatch.setenv('DATABASE_PATH', '/tmp/test.db')
        monkeypatch.setenv('LOG_LEVEL', 'DEBUG')

        from src.cli import load_config

        config = load_config()

        assert config['gitlab_token'] == 'test-token'
        assert config['gitlab_url'] == 'https://gitlab.com'
        assert config['gitlab_groups'] == ['group1', 'group2']
        assert config['gitlab_fetch_all'] is True
        assert config['db_path'] == '/tmp/test.db'
        assert config['log_level'] == 'DEBUG'

    def test_load_config_defaults(self, monkeypatch):
        """Test configuration defaults when env vars not set."""
        # Clear relevant env vars
        monkeypatch.delenv('GITLAB_URL', raising=False)
        monkeypatch.delenv('DATABASE_PATH', raising=False)
        monkeypatch.delenv('LOG_LEVEL', raising=False)
        monkeypatch.delenv('GITLAB_FETCH_ALL_GROUPS', raising=False)

        from src.cli import load_config

        config = load_config()

        assert config['gitlab_url'] == 'https://gitlab.com'
        assert config['db_path'] == './data/gitlab_connector.db'
        assert config['log_level'] == 'INFO'
        assert config['gitlab_fetch_all'] is False

    def test_validate_config_missing_token(self, capsys):
        """Test config validation fails when token is missing."""
        from src.cli import validate_config

        config = {
            'gitlab_token': None,
            'gitlab_fetch_all': False,
            'gitlab_groups': []
        }

        with pytest.raises(SystemExit) as exc_info:
            validate_config(config)

        assert exc_info.value.code == 1

    def test_validate_config_no_groups_sets_fetch_all(self):
        """Test that fetch_all is set when no groups specified."""
        from src.cli import validate_config

        config = {
            'gitlab_token': 'test-token',
            'gitlab_fetch_all': False,
            'gitlab_groups': []
        }

        validate_config(config)

        assert config['gitlab_fetch_all'] is True

    @patch('src.cli.GitLabConnector')
    @patch('src.cli.load_config')
    def test_cmd_fetch_with_error(self, mock_load_config, mock_connector_class):
        """Test fetch command when an error occurs."""
        # Mock configuration
        mock_load_config.return_value = {
            'gitlab_token': 'test-token',
            'gitlab_url': 'https://gitlab.com',
            'gitlab_groups': ['test-group'],
            'gitlab_fetch_all': False,
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock connector
        mock_connector = Mock()
        mock_connector_class.return_value = mock_connector

        mock_connector.test_connection.return_value = {
            'authenticated': True,
            'username': 'testuser',
            'name': 'Test User'
        }

        mock_connector.fetch_and_store_all.return_value = {
            'status': 'error',
            'error_message': 'API Error',
            'duration_seconds': 1.0,
            'groups_fetched': 0,
            'projects_fetched': 0,
            'users_fetched': 0,
            'group_members_fetched': 0,
            'project_members_fetched': 0,
            'protected_branches_fetched': 0
        }

        # Mock args
        mock_args = Mock()

        # Import and run
        from src.cli import cmd_fetch

        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            cmd_fetch(mock_args)

        assert exc_info.value.code == 1

    @patch('src.cli.GitLabConnector')
    @patch('src.cli.load_config')
    def test_cmd_fetch_authentication_failure(self, mock_load_config, mock_connector_class):
        """Test fetch command when authentication fails."""
        # Mock configuration
        mock_load_config.return_value = {
            'gitlab_token': 'invalid-token',
            'gitlab_url': 'https://gitlab.com',
            'gitlab_groups': [],
            'gitlab_fetch_all': True,
            'db_path': ':memory:',
            'log_level': 'INFO'
        }

        # Mock connector
        mock_connector = Mock()
        mock_connector_class.return_value = mock_connector

        mock_connector.test_connection.return_value = {
            'authenticated': False,
            'error': 'Invalid token'
        }

        # Mock args
        mock_args = Mock()

        # Import and run
        from src.cli import cmd_fetch

        # Should exit with code 1
        with pytest.raises(SystemExit) as exc_info:
            cmd_fetch(mock_args)

        assert exc_info.value.code == 1

    def test_setup_logging(self):
        """Test logging setup."""
        from src.cli import setup_logging

        # Should not raise exception
        setup_logging('INFO')
        setup_logging('DEBUG')
        setup_logging('WARNING')
