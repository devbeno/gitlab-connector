"""
Tests for GitLab client module.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from src.gitlab_client import GitLabClient
import gitlab


class TestGitLabClient:
    """Test GitLabClient class."""

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_client_initialization(self, mock_gitlab):
        """Test GitLab client initialization."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')

        assert client.gitlab_url == 'https://gitlab.com'
        mock_instance.auth.assert_called_once()

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_authentication_failure(self, mock_gitlab):
        """Test authentication failure handling."""
        mock_instance = Mock()
        mock_instance.auth.side_effect = gitlab.exceptions.GitlabAuthenticationError('Invalid token')
        mock_gitlab.return_value = mock_instance

        with pytest.raises(gitlab.exceptions.GitlabAuthenticationError):
            GitLabClient('https://gitlab.com', 'invalid-token')

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_connection_test(self, mock_gitlab):
        """Test connection test method."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_user.name = 'Test User'
        mock_user.email = 'test@example.com'
        mock_user.is_admin = False
        mock_instance.user = mock_user
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        result = client.test_connection()

        assert result['authenticated'] is True
        assert result['username'] == 'testuser'
        assert result['name'] == 'Test User'
        assert result['gitlab_url'] == 'https://gitlab.com'

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_groups(self, mock_gitlab, sample_group_data):
        """Test fetching groups."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock groups.get
        mock_group = Mock()
        mock_group.id = sample_group_data['id']
        mock_group.full_path = sample_group_data['full_path']
        mock_group.attributes = sample_group_data
        mock_group.subgroups.list.return_value = []

        mock_instance.groups.get.return_value = mock_group
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        groups = client.fetch_groups(group_paths=['test-group'])

        assert len(groups) == 1
        assert groups[0]['id'] == sample_group_data['id']
        assert groups[0]['full_path'] == sample_group_data['full_path']

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_all_groups(self, mock_gitlab, sample_group_data):
        """Test fetching all accessible groups."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock groups.list
        mock_group = Mock()
        mock_group.id = sample_group_data['id']
        mock_instance.groups.list.return_value = [mock_group]

        # Mock groups.get
        mock_detailed_group = Mock()
        mock_detailed_group.attributes = sample_group_data
        mock_instance.groups.get.return_value = mock_detailed_group

        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        groups = client.fetch_groups(fetch_all=True)

        assert len(groups) >= 1
        mock_instance.groups.list.assert_called_once()

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_group_projects(self, mock_gitlab, sample_project_data):
        """Test fetching projects from a group."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock group
        mock_group = Mock()
        mock_project_ref = Mock()
        mock_project_ref.id = sample_project_data['id']
        mock_group.projects.list.return_value = [mock_project_ref]

        mock_instance.groups.get.return_value = mock_group

        # Mock project details
        mock_project = Mock()
        mock_project.attributes = sample_project_data
        mock_instance.projects.get.return_value = mock_project

        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        projects = client.fetch_group_projects(12345)

        assert len(projects) == 1
        assert projects[0]['id'] == sample_project_data['id']

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_group_members(self, mock_gitlab, sample_member_data):
        """Test fetching group members."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock group and members
        mock_group = Mock()
        mock_member = Mock()
        mock_member.attributes = sample_member_data
        mock_member.username = sample_member_data['username']
        mock_group.members.list.return_value = [mock_member]

        mock_instance.groups.get.return_value = mock_group
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        members = client.fetch_group_members(12345)

        assert len(members) == 1
        assert members[0]['username'] == sample_member_data['username']

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_protected_branches(self, mock_gitlab, sample_protected_branch_data):
        """Test fetching protected branches."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock project and protected branches
        mock_project = Mock()
        mock_branch = Mock()
        mock_branch.attributes = sample_protected_branch_data
        mock_branch.name = sample_protected_branch_data['name']
        mock_project.protectedbranches.list.return_value = [mock_branch]

        mock_instance.projects.get.return_value = mock_project
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        branches = client.fetch_protected_branches(67890)

        assert len(branches) == 1
        assert branches[0]['name'] == 'main'

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_error_handling_group_not_found(self, mock_gitlab):
        """Test error handling when group is not found."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.groups.get.side_effect = gitlab.exceptions.GitlabGetError('Not found')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        groups = client.fetch_groups(group_paths=['nonexistent-group'])

        # Should return empty list, not raise exception
        assert groups == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_user_details(self, mock_gitlab, sample_user_data):
        """Test fetching user details."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock user details
        mock_fetched_user = Mock()
        mock_fetched_user.attributes = sample_user_data
        mock_instance.users.get.return_value = mock_fetched_user

        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        user = client.fetch_user_details(111)

        assert user is not None
        assert user['username'] == sample_user_data['username']
        assert user['email'] == sample_user_data['email']

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_rate_limit_info(self, mock_gitlab):
        """Test getting rate limit information."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        info = client.get_rate_limit_info()

        assert 'note' in info
        assert 'gitlab_url' in info
        assert info['gitlab_url'] == 'https://gitlab.com'

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_connection_test_exception(self, mock_gitlab):
        """Test connection test when an exception occurs."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user
        mock_instance.auth.side_effect = Exception('Connection error')
        mock_gitlab.return_value = mock_instance

        # Should raise exception during init
        with pytest.raises(Exception):
            GitLabClient('https://gitlab.com', 'glpat-test-token')

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_groups_with_subgroups(self, mock_gitlab, sample_group_data):
        """Test fetching groups with subgroups."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock parent group
        mock_group = Mock()
        mock_group.id = sample_group_data['id']
        mock_group.full_path = sample_group_data['full_path']
        mock_group.attributes = sample_group_data

        # Mock subgroup
        subgroup_data = sample_group_data.copy()
        subgroup_data['id'] = 99999
        subgroup_data['full_path'] = 'test-group/subgroup'
        mock_subgroup_ref = Mock()
        mock_subgroup_ref.id = 99999

        mock_group.subgroups.list.return_value = [mock_subgroup_ref]

        # Mock detailed subgroup
        mock_detailed_subgroup = Mock()
        mock_detailed_subgroup.attributes = subgroup_data

        def get_group(group_id):
            if group_id == 'test-group':
                return mock_group
            elif group_id == 99999:
                return mock_detailed_subgroup
            raise gitlab.exceptions.GitlabGetError()

        mock_instance.groups.get.side_effect = get_group
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        groups = client.fetch_groups(group_paths=['test-group'])

        # Should include parent and subgroup
        assert len(groups) == 2

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_all_projects_error_handling(self, mock_gitlab):
        """Test fetch_all_projects with error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.projects.list.side_effect = Exception('API Error')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        projects = client.fetch_all_projects()

        # Should return empty list on error
        assert projects == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_group_projects_error(self, mock_gitlab):
        """Test fetch_group_projects with error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.groups.get.side_effect = Exception('Not found')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        projects = client.fetch_group_projects(12345)

        # Should return empty list on error
        assert projects == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_group_projects_with_project_error(self, mock_gitlab, sample_project_data):
        """Test fetch_group_projects when individual project fetch fails."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock group
        mock_group = Mock()
        mock_project_ref = Mock()
        mock_project_ref.id = sample_project_data['id']
        mock_group.projects.list.return_value = [mock_project_ref]
        mock_instance.groups.get.return_value = mock_group

        # Mock project fetch fails
        mock_instance.projects.get.side_effect = Exception('Project error')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        projects = client.fetch_group_projects(12345)

        # Should return empty list (all projects failed)
        assert projects == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_group_members_error(self, mock_gitlab):
        """Test fetch_group_members with error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.groups.get.side_effect = Exception('Group not found')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        members = client.fetch_group_members(12345)

        # Should return empty list on error
        assert members == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_project_members_error(self, mock_gitlab):
        """Test fetch_project_members with error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.projects.get.side_effect = Exception('Project not found')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        members = client.fetch_project_members(67890)

        # Should return empty list on error
        assert members == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_protected_branches_error(self, mock_gitlab):
        """Test fetch_protected_branches with error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.projects.get.side_effect = Exception('Project not found')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        branches = client.fetch_protected_branches(67890)

        # Should return empty list on error
        assert branches == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_user_details_error(self, mock_gitlab):
        """Test fetch_user_details when user not found."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.users.get.side_effect = Exception('User not found')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        user = client.fetch_user_details(111)

        # Should return None on error
        assert user is None

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_all_users_error(self, mock_gitlab):
        """Test fetch_all_users with error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.users.list.side_effect = Exception('API Error')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        users = client.fetch_all_users()

        # Should return empty list on error
        assert users == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_all_users_with_user_detail_error(self, mock_gitlab):
        """Test fetch_all_users when fetching details fails for a user."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock users list
        mock_user_obj = Mock()
        mock_user_obj.id = 111
        mock_user_obj.username = 'testuser1'
        mock_user_obj.attributes = {'id': 111, 'username': 'testuser1'}
        mock_instance.users.list.return_value = [mock_user_obj]

        # Mock user details fetch fails
        mock_instance.users.get.side_effect = Exception('User details error')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        users = client.fetch_all_users()

        # Should return user with basic attributes
        assert len(users) == 1
        assert users[0]['username'] == 'testuser1'

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_rate_limit_info_exception(self, mock_gitlab):
        """Test get_rate_limit_info with exception."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')

        # Should still return info dict even if exception
        info = client.get_rate_limit_info()
        assert 'gitlab_url' in info

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_all_groups_with_error(self, mock_gitlab):
        """Test fetch_groups with fetch_all=True and error."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        mock_instance.groups.list.side_effect = Exception('API Error')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        groups = client.fetch_groups(fetch_all=True)

        # Should return empty list on error
        assert groups == []

    @patch('src.gitlab_client.gitlab.Gitlab')
    def test_fetch_groups_get_detailed_error(self, mock_gitlab):
        """Test fetch_groups when getting detailed group fails."""
        mock_instance = Mock()
        mock_user = Mock()
        mock_user.username = 'testuser'
        mock_instance.user = mock_user

        # Mock basic group
        mock_group = Mock()
        mock_group.id = 12345
        mock_instance.groups.list.return_value = [mock_group]

        # Mock detailed fetch fails
        mock_instance.groups.get.side_effect = Exception('Cannot get details')
        mock_gitlab.return_value = mock_instance

        client = GitLabClient('https://gitlab.com', 'glpat-test-token')
        groups = client.fetch_groups(fetch_all=True)

        # Should return empty list
        assert groups == []
