"""
GitLab API client module.
Handles authentication and data fetching from GitLab API.
"""

import gitlab
import logging
from typing import List, Dict, Any, Optional
from time import time

logger = logging.getLogger(__name__)


class GitLabClient:
    """GitLab API client for fetching organization data."""

    def __init__(self, gitlab_url: str, private_token: str):
        """Initialize GitLab client.

        Args:
            gitlab_url: GitLab instance URL (e.g., https://gitlab.com)
            private_token: GitLab Personal Access Token
        """
        self.gitlab_url = gitlab_url
        self.gl = gitlab.Gitlab(gitlab_url, private_token=private_token)
        try:
            self.gl.auth()
            self.current_user = self.gl.user
            logger.info(f"Authenticated as {self.current_user.username} on {gitlab_url}")
        except gitlab.exceptions.GitlabAuthenticationError as e:
            logger.error(f"Authentication failed: {e}")
            raise

    def test_connection(self) -> Dict[str, Any]:
        """Test the GitLab connection and return current user info."""
        try:
            user = self.gl.user
            return {
                'authenticated': True,
                'username': user.username,
                'name': user.name,
                'email': getattr(user, 'email', None),
                'is_admin': getattr(user, 'is_admin', False),
                'gitlab_url': self.gitlab_url
            }
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return {'authenticated': False, 'error': str(e)}

    def fetch_groups(self, group_paths: Optional[List[str]] = None, fetch_all: bool = False) -> List[Dict[str, Any]]:
        """Fetch groups from GitLab.

        Args:
            group_paths: List of specific group paths to fetch (e.g., ['mygroup', 'org/subgroup'])
            fetch_all: If True, fetch all accessible groups

        Returns:
            List of group dictionaries
        """
        groups = []

        if fetch_all or not group_paths:
            logger.info("Fetching all accessible groups...")
            try:
                all_groups = self.gl.groups.list(all=True, get_all=True)
                for group in all_groups:
                    # Get detailed group info
                    detailed_group = self.gl.groups.get(group.id)
                    groups.append(detailed_group.attributes)
                    logger.debug(f"Fetched group: {detailed_group.full_path}")
            except Exception as e:
                logger.error(f"Error fetching all groups: {e}")

        else:
            # Fetch specific groups
            for group_path in group_paths:
                try:
                    logger.info(f"Fetching group: {group_path}")
                    group = self.gl.groups.get(group_path)
                    groups.append(group.attributes)

                    # Also fetch subgroups
                    logger.info(f"Fetching subgroups of {group_path}...")
                    subgroups = group.subgroups.list(all=True, get_all=True)
                    for subgroup in subgroups:
                        detailed_subgroup = self.gl.groups.get(subgroup.id)
                        groups.append(detailed_subgroup.attributes)
                        logger.debug(f"Fetched subgroup: {detailed_subgroup.full_path}")

                except gitlab.exceptions.GitlabGetError as e:
                    logger.error(f"Error fetching group {group_path}: {e}")

        logger.info(f"Fetched {len(groups)} groups total")
        return groups

    def fetch_group_projects(self, group_id: int) -> List[Dict[str, Any]]:
        """Fetch all projects in a group.

        Args:
            group_id: GitLab group ID

        Returns:
            List of project dictionaries
        """
        projects = []
        try:
            group = self.gl.groups.get(group_id)
            group_projects = group.projects.list(all=True, get_all=True, include_subgroups=True)

            for project_ref in group_projects:
                try:
                    # Get detailed project info
                    project = self.gl.projects.get(project_ref.id)
                    projects.append(project.attributes)
                    logger.debug(f"Fetched project: {project.path_with_namespace}")
                except Exception as e:
                    logger.warning(f"Error fetching project {project_ref.id}: {e}")

        except Exception as e:
            logger.error(f"Error fetching projects for group {group_id}: {e}")

        return projects

    def fetch_all_projects(self) -> List[Dict[str, Any]]:
        """Fetch all accessible projects.

        Returns:
            List of project dictionaries
        """
        projects = []
        try:
            logger.info("Fetching all accessible projects...")
            all_projects = self.gl.projects.list(all=True, get_all=True)

            for project_ref in all_projects:
                try:
                    project = self.gl.projects.get(project_ref.id)
                    projects.append(project.attributes)
                    logger.debug(f"Fetched project: {project.path_with_namespace}")
                except Exception as e:
                    logger.warning(f"Error fetching project {project_ref.id}: {e}")

        except Exception as e:
            logger.error(f"Error fetching all projects: {e}")

        logger.info(f"Fetched {len(projects)} projects total")
        return projects

    def fetch_group_members(self, group_id: int) -> List[Dict[str, Any]]:
        """Fetch members of a group.

        Args:
            group_id: GitLab group ID

        Returns:
            List of member dictionaries
        """
        members = []
        try:
            group = self.gl.groups.get(group_id)
            group_members = group.members.list(all=True, get_all=True)

            for member in group_members:
                members.append(member.attributes)
                logger.debug(f"Fetched group member: {member.username}")

        except Exception as e:
            logger.error(f"Error fetching members for group {group_id}: {e}")

        return members

    def fetch_project_members(self, project_id: int) -> List[Dict[str, Any]]:
        """Fetch members of a project.

        Args:
            project_id: GitLab project ID

        Returns:
            List of member dictionaries
        """
        members = []
        try:
            project = self.gl.projects.get(project_id)
            project_members = project.members.list(all=True, get_all=True)

            for member in project_members:
                members.append(member.attributes)
                logger.debug(f"Fetched project member: {member.username}")

        except Exception as e:
            logger.error(f"Error fetching members for project {project_id}: {e}")

        return members

    def fetch_protected_branches(self, project_id: int) -> List[Dict[str, Any]]:
        """Fetch protected branches for a project.

        Args:
            project_id: GitLab project ID

        Returns:
            List of protected branch dictionaries
        """
        branches = []
        try:
            project = self.gl.projects.get(project_id)
            protected_branches = project.protectedbranches.list(all=True, get_all=True)

            for branch in protected_branches:
                branches.append(branch.attributes)
                logger.debug(f"Fetched protected branch: {branch.name}")

        except Exception as e:
            logger.error(f"Error fetching protected branches for project {project_id}: {e}")

        return branches

    def fetch_user_details(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Fetch detailed information about a user.

        Args:
            user_id: GitLab user ID

        Returns:
            User dictionary or None if error
        """
        try:
            user = self.gl.users.get(user_id)
            return user.attributes
        except Exception as e:
            logger.warning(f"Error fetching user {user_id}: {e}")
            return None

    def fetch_all_users(self) -> List[Dict[str, Any]]:
        """Fetch all accessible users (requires admin privileges for full list).

        Returns:
            List of user dictionaries
        """
        users = []
        try:
            logger.info("Fetching all accessible users...")
            all_users = self.gl.users.list(all=True, get_all=True)

            for user in all_users:
                # Try to get detailed user info if possible
                detailed_user = self.fetch_user_details(user.id)
                if detailed_user:
                    users.append(detailed_user)
                else:
                    users.append(user.attributes)

                logger.debug(f"Fetched user: {user.username}")

        except Exception as e:
            logger.error(f"Error fetching all users: {e}")

        logger.info(f"Fetched {len(users)} users total")
        return users

    def get_rate_limit_info(self) -> Dict[str, Any]:
        """Get current rate limit information."""
        try:
            # GitLab doesn't have a direct rate limit endpoint
            # But we can check headers from last request
            return {
                'note': 'GitLab.com allows 2000 requests/min per user. Self-hosted may vary.',
                'gitlab_url': self.gitlab_url
            }
        except Exception as e:
            logger.warning(f"Error getting rate limit info: {e}")
            return {}
