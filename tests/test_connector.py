"""
Tests for connector module.
"""

import pytest
from unittest.mock import Mock, patch
from src.connector import GitLabConnector


class TestGitLabConnector:
    """Test GitLabConnector class."""

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_connector_initialization(self, mock_client, mock_db, temp_db):
        """Test connector initialization."""
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)

        assert connector.gitlab_url == 'https://gitlab.com'
        mock_client.assert_called_once_with('https://gitlab.com', 'glpat-test-token')
        mock_db.assert_called_once_with(temp_db)

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_fetch_and_store_all(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_group_data,
        sample_project_data,
        sample_user_data
    ):
        """Test complete fetch and store workflow."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Mock fetch methods
        mock_client.fetch_groups.return_value = [sample_group_data]
        mock_client.fetch_group_projects.return_value = [sample_project_data]
        mock_client.fetch_group_members.return_value = [sample_user_data]
        mock_client.fetch_project_members.return_value = []
        mock_client.fetch_protected_branches.return_value = []

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['test-group'])

        # Verify stats
        assert stats['status'] == 'success'
        assert stats['groups_fetched'] == 1
        assert stats['projects_fetched'] == 1
        assert stats['users_fetched'] == 1

        # Verify database calls
        mock_db.insert_group.assert_called_once()
        mock_db.insert_project.assert_called_once()
        mock_db.insert_user.assert_called_once()
        mock_db.record_fetch_metadata.assert_called_once()

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_fetch_with_error_handling(self, mock_client_class, mock_db_class, temp_db):
        """Test error handling during fetch."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Simulate an error during fetch
        mock_client.fetch_groups.side_effect = Exception('API Error')

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['test-group'])

        # Verify error was handled
        assert stats['status'] == 'error'
        assert 'API Error' in stats['error_message']
        mock_db.record_fetch_metadata.assert_called_once()

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_fetch_all_groups(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_group_data,
        sample_project_data
    ):
        """Test fetching all accessible groups."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Mock fetch methods
        mock_client.fetch_groups.return_value = [sample_group_data]
        mock_client.fetch_group_projects.return_value = [sample_project_data]
        mock_client.fetch_group_members.return_value = []
        mock_client.fetch_project_members.return_value = []
        mock_client.fetch_protected_branches.return_value = []

        # Create connector and run fetch with fetch_all=True
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(fetch_all_groups=True)

        # Verify fetch_groups was called with fetch_all=True
        mock_client.fetch_groups.assert_called_once_with(None, True)
        assert stats['status'] == 'success'

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_get_snapshot(self, mock_client_class, mock_db_class, temp_db):
        """Test getting snapshot from connector."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db.get_snapshot.return_value = {'test': 'snapshot'}
        mock_db_class.return_value = mock_db

        # Create connector and get snapshot
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        snapshot = connector.get_snapshot()

        assert snapshot == {'test': 'snapshot'}
        mock_db.get_snapshot.assert_called_once()

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_test_connection(self, mock_client_class, mock_db_class, temp_db):
        """Test connection test method."""
        # Setup mocks
        mock_client = Mock()
        mock_client.test_connection.return_value = {'authenticated': True, 'username': 'testuser'}
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Create connector and test connection
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        result = connector.test_connection()

        assert result['authenticated'] is True
        assert result['username'] == 'testuser'
        mock_client.test_connection.assert_called_once()

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_deduplication_of_projects(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_group_data,
        sample_project_data
    ):
        """Test that duplicate projects are deduplicated."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Return duplicate projects
        mock_client.fetch_groups.return_value = [sample_group_data]
        mock_client.fetch_group_projects.return_value = [sample_project_data, sample_project_data]
        mock_client.fetch_group_members.return_value = []
        mock_client.fetch_project_members.return_value = []
        mock_client.fetch_protected_branches.return_value = []

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['test-group'])

        # Should only insert project once (deduplicated)
        assert stats['projects_fetched'] == 1
        assert mock_db.insert_project.call_count == 1

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_user_deduplication(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_group_data,
        sample_user_data
    ):
        """Test that users appearing in multiple places are deduplicated."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Same user in group and project
        mock_client.fetch_groups.return_value = [sample_group_data]
        mock_client.fetch_group_projects.return_value = []
        mock_client.fetch_group_members.return_value = [sample_user_data]
        mock_client.fetch_project_members.return_value = []
        mock_client.fetch_protected_branches.return_value = []

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['test-group'])

        # Should only count unique users
        assert stats['users_fetched'] == 1
        assert mock_db.insert_user.call_count == 1

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_close_connection(self, mock_client_class, mock_db_class, temp_db):
        """Test closing database connection."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Create connector and close
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        connector.close()

        mock_db.close.assert_called_once()

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_fetch_all_projects_when_no_groups(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_project_data
    ):
        """Test fetching all projects when groups list is empty."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # No groups returned
        mock_client.fetch_groups.return_value = []
        mock_client.fetch_all_projects.return_value = [sample_project_data]
        mock_client.fetch_group_members.return_value = []
        mock_client.fetch_project_members.return_value = []
        mock_client.fetch_protected_branches.return_value = []

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['nonexistent-group'])

        # Should fetch all projects instead
        mock_client.fetch_all_projects.assert_called_once()
        assert stats['projects_fetched'] == 1

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_project_members_new_users(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_group_data,
        sample_project_data
    ):
        """Test when project members include new users not in groups."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # User in project but not in group
        group_user = {'id': 1, 'username': 'user1', 'access_level': 50}
        project_user = {'id': 2, 'username': 'user2', 'access_level': 40}

        mock_client.fetch_groups.return_value = [sample_group_data]
        mock_client.fetch_group_projects.return_value = [sample_project_data]
        mock_client.fetch_group_members.return_value = [group_user]
        mock_client.fetch_project_members.return_value = [project_user]
        mock_client.fetch_protected_branches.return_value = []

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['test-group'])

        # Should insert both users
        assert mock_db.insert_user.call_count == 2
        assert stats['users_fetched'] == 2

    @patch('src.connector.Database')
    @patch('src.connector.GitLabClient')
    def test_fetch_with_protected_branches(
        self,
        mock_client_class,
        mock_db_class,
        temp_db,
        sample_group_data,
        sample_project_data,
        sample_protected_branch_data
    ):
        """Test fetching with protected branches."""
        # Setup mocks
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        mock_db = Mock()
        mock_db_class.return_value = mock_db

        # Mock with protected branches
        mock_client.fetch_groups.return_value = [sample_group_data]
        mock_client.fetch_group_projects.return_value = [sample_project_data]
        mock_client.fetch_group_members.return_value = []
        mock_client.fetch_project_members.return_value = []
        mock_client.fetch_protected_branches.return_value = [sample_protected_branch_data, sample_protected_branch_data]

        # Create connector and run fetch
        connector = GitLabConnector('https://gitlab.com', 'glpat-test-token', temp_db)
        stats = connector.fetch_and_store_all(group_paths=['test-group'])

        # Should insert protected branches
        assert mock_db.insert_protected_branch.call_count == 2
        assert stats['protected_branches_fetched'] == 2
