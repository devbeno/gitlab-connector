"""
Main connector module that orchestrates data fetching and storage.
"""

import logging
from time import time
from typing import Dict, Any, List, Optional
from .gitlab_client import GitLabClient
from .database import Database

logger = logging.getLogger(__name__)


class GitLabConnector:
    """Main connector class that fetches from GitLab and stores in database."""

    def __init__(self, gitlab_url: str, private_token: str, db_path: str):
        """Initialize the connector.

        Args:
            gitlab_url: GitLab instance URL
            private_token: GitLab Personal Access Token
            db_path: Path to SQLite database
        """
        self.client = GitLabClient(gitlab_url, private_token)
        self.db = Database(db_path)
        self.gitlab_url = gitlab_url
        logger.info("GitLab Connector initialized")

    def fetch_and_store_all(self, group_paths: Optional[List[str]] = None, fetch_all_groups: bool = False) -> Dict[str, Any]:
        """Fetch all data from GitLab and store in database.

        Args:
            group_paths: List of specific group paths to fetch
            fetch_all_groups: If True, fetch all accessible groups

        Returns:
            Dictionary with fetch statistics
        """
        start_time = time()
        stats = {
            'groups_fetched': 0,
            'projects_fetched': 0,
            'users_fetched': 0,
            'group_members_fetched': 0,
            'project_members_fetched': 0,
            'protected_branches_fetched': 0,
            'status': 'success',
            'error_message': None
        }

        try:
            # 1. Fetch groups
            logger.info("Starting data fetch from GitLab...")
            logger.info(f"Target: {self.gitlab_url}")

            groups = self.client.fetch_groups(group_paths, fetch_all_groups)
            stats['groups_fetched'] = len(groups)
            logger.info(f"Fetched {len(groups)} groups")

            # Store groups
            for group in groups:
                self.db.insert_group(group)

            # 2. Fetch projects (from groups or all)
            all_projects = []
            if groups:
                logger.info("Fetching projects from groups...")
                for group in groups:
                    projects = self.client.fetch_group_projects(group['id'])
                    all_projects.extend(projects)
                    logger.info(f"Fetched {len(projects)} projects from group {group['full_path']}")
            else:
                logger.info("Fetching all accessible projects...")
                all_projects = self.client.fetch_all_projects()

            # Deduplicate projects
            unique_projects = {p['id']: p for p in all_projects}.values()
            stats['projects_fetched'] = len(unique_projects)
            logger.info(f"Fetched {len(unique_projects)} unique projects")

            # Store projects
            for project in unique_projects:
                self.db.insert_project(project)

            # 3. Fetch group members
            logger.info("Fetching group members...")
            all_users = {}  # Track unique users

            for group in groups:
                members = self.client.fetch_group_members(group['id'])
                for member in members:
                    # Store user if not already stored
                    if member['id'] not in all_users:
                        all_users[member['id']] = member
                        self.db.insert_user(member)

                    # Store group membership
                    self.db.insert_group_member(group['id'], member)
                    stats['group_members_fetched'] += 1

                logger.info(f"Fetched {len(members)} members from group {group['full_path']}")

            # 4. Fetch project members
            logger.info("Fetching project members...")
            for project in unique_projects:
                members = self.client.fetch_project_members(project['id'])
                for member in members:
                    # Store user if not already stored
                    if member['id'] not in all_users:
                        all_users[member['id']] = member
                        self.db.insert_user(member)

                    # Store project membership
                    self.db.insert_project_member(project['id'], member)
                    stats['project_members_fetched'] += 1

                logger.debug(f"Fetched {len(members)} members from project {project['path_with_namespace']}")

            stats['users_fetched'] = len(all_users)
            logger.info(f"Stored {len(all_users)} unique users")

            # 5. Fetch protected branches
            logger.info("Fetching protected branches...")
            for project in unique_projects:
                branches = self.client.fetch_protected_branches(project['id'])
                for branch in branches:
                    self.db.insert_protected_branch(project['id'], branch)
                    stats['protected_branches_fetched'] += 1

                if branches:
                    logger.debug(f"Fetched {len(branches)} protected branches from {project['path_with_namespace']}")

            logger.info(f"Fetched {stats['protected_branches_fetched']} protected branches total")

            # Record metadata
            duration = time() - start_time
            stats['duration_seconds'] = duration
            stats['gitlab_url'] = self.gitlab_url

            self.db.record_fetch_metadata(stats)

            logger.info(f"✓ Data fetch completed successfully in {duration:.2f} seconds")
            logger.info(f"Summary: {stats['groups_fetched']} groups, {stats['projects_fetched']} projects, "
                       f"{stats['users_fetched']} users")

        except Exception as e:
            logger.error(f"Error during data fetch: {e}", exc_info=True)
            stats['status'] = 'error'
            stats['error_message'] = str(e)
            stats['duration_seconds'] = time() - start_time
            self.db.record_fetch_metadata(stats)

        return stats

    def get_snapshot(self) -> Dict[str, Any]:
        """Get a snapshot of all stored data.

        Returns:
            Dictionary containing all data and statistics
        """
        return self.db.get_snapshot()

    def test_connection(self) -> Dict[str, Any]:
        """Test GitLab connection.

        Returns:
            Connection test results
        """
        return self.client.test_connection()

    def close(self):
        """Close database connection."""
        self.db.close()
