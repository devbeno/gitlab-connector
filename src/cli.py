"""
CLI interface for GitLab Connector.
Provides fetch and snapshot commands.
"""

import sys
import json
import logging
import argparse
from pathlib import Path
from dotenv import load_dotenv
import os
from .connector import GitLabConnector

# Setup logging
def setup_logging(level: str = "INFO"):
    """Configure logging for the application."""
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def load_config():
    """Load configuration from environment variables."""
    # Load .env file
    load_dotenv()

    config = {
        'gitlab_token': os.getenv('GITLAB_TOKEN'),
        'gitlab_url': os.getenv('GITLAB_URL', 'https://gitlab.com'),
        'gitlab_groups': os.getenv('GITLAB_GROUPS', '').split(',') if os.getenv('GITLAB_GROUPS') else [],
        'gitlab_fetch_all': os.getenv('GITLAB_FETCH_ALL_GROUPS', 'false').lower() == 'true',
        'db_path': os.getenv('DATABASE_PATH', './data/gitlab_connector.db'),
        'log_level': os.getenv('LOG_LEVEL', 'INFO')
    }

    # Clean up empty group strings
    config['gitlab_groups'] = [g.strip() for g in config['gitlab_groups'] if g.strip()]

    return config


def validate_config(config):
    """Validate required configuration."""
    if not config['gitlab_token']:
        print("❌ Error: GITLAB_TOKEN not found in environment variables")
        print("Please create a .env file with your GitLab token")
        print("See .env.example for reference")
        sys.exit(1)

    if not config['gitlab_fetch_all'] and not config['gitlab_groups']:
        print("⚠️  Warning: No groups specified and GITLAB_FETCH_ALL_GROUPS=false")
        print("Will fetch all accessible groups and projects")
        config['gitlab_fetch_all'] = True


def cmd_fetch(args):
    """Execute the fetch command."""
    config = load_config()
    setup_logging(config['log_level'])
    validate_config(config)

    logger = logging.getLogger(__name__)

    try:
        logger.info("=" * 60)
        logger.info("GitLab Connector - Fetch Data")
        logger.info("=" * 60)

        # Initialize connector
        connector = GitLabConnector(
            gitlab_url=config['gitlab_url'],
            private_token=config['gitlab_token'],
            db_path=config['db_path']
        )

        # Test connection
        logger.info("Testing GitLab connection...")
        test_result = connector.test_connection()

        if test_result.get('authenticated'):
            logger.info(f"✓ Connected as {test_result['username']} ({test_result.get('name', 'N/A')})")
        else:
            logger.error(f"✗ Authentication failed: {test_result.get('error')}")
            sys.exit(1)

        # Fetch data
        if config['gitlab_fetch_all']:
            logger.info("Fetching all accessible groups and projects...")
            stats = connector.fetch_and_store_all(fetch_all_groups=True)
        elif config['gitlab_groups']:
            logger.info(f"Fetching specific groups: {', '.join(config['gitlab_groups'])}")
            stats = connector.fetch_and_store_all(group_paths=config['gitlab_groups'])
        else:
            logger.info("Fetching all accessible data...")
            stats = connector.fetch_and_store_all(fetch_all_groups=True)

        # Display summary
        logger.info("=" * 60)
        logger.info("Fetch Summary")
        logger.info("=" * 60)
        logger.info(f"Status: {stats['status']}")
        logger.info(f"Duration: {stats['duration_seconds']:.2f} seconds")
        logger.info(f"Groups: {stats['groups_fetched']}")
        logger.info(f"Projects: {stats['projects_fetched']}")
        logger.info(f"Users: {stats['users_fetched']}")
        logger.info(f"Group Members: {stats['group_members_fetched']}")
        logger.info(f"Project Members: {stats['project_members_fetched']}")
        logger.info(f"Protected Branches: {stats['protected_branches_fetched']}")

        if stats['status'] == 'error':
            logger.error(f"Error: {stats['error_message']}")
            sys.exit(1)

        logger.info("=" * 60)
        logger.info(f"✓ Data stored in: {config['db_path']}")
        logger.info("Run 'python -m src.cli snapshot' to view the data")

        connector.close()

    except KeyboardInterrupt:
        logger.info("\n\nFetch interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


def cmd_snapshot(args):
    """Execute the snapshot command."""
    config = load_config()
    setup_logging(config['log_level'])

    logger = logging.getLogger(__name__)

    try:
        logger.info("=" * 60)
        logger.info("GitLab Connector - Snapshot")
        logger.info("=" * 60)

        # Check if database exists
        if not Path(config['db_path']).exists():
            logger.error(f"❌ Database not found at: {config['db_path']}")
            logger.error("Run 'fetch' command first to collect data")
            sys.exit(1)

        # Initialize connector (doesn't need GitLab token for snapshot)
        from .database import Database
        db = Database(config['db_path'])

        # Get snapshot
        snapshot = db.get_snapshot()

        # Display or output
        if args.format == 'json':
            print(json.dumps(snapshot, indent=2, default=str))
        elif args.format == 'summary':
            print("\n" + "=" * 60)
            print("GitLab Data Snapshot Summary")
            print("=" * 60)
            print(f"Snapshot Time: {snapshot['snapshot_time']}")
            print(f"\nStatistics:")
            for key, value in snapshot['statistics'].items():
                print(f"  {key.replace('_', ' ').title()}: {value}")

            print(f"\nGroups ({len(snapshot['groups'])}):")
            for group in snapshot['groups'][:10]:  # Show first 10
                print(f"  - {group['full_path']} ({group['visibility']})")
            if len(snapshot['groups']) > 10:
                print(f"  ... and {len(snapshot['groups']) - 10} more")

            print(f"\nProjects ({len(snapshot['projects'])}):")
            for project in snapshot['projects'][:10]:  # Show first 10
                print(f"  - {project['full_path']} ({project['visibility']})")
            if len(snapshot['projects']) > 10:
                print(f"  ... and {len(snapshot['projects']) - 10} more")

            print(f"\nUsers ({len(snapshot['users'])}):")
            for user in snapshot['users'][:10]:  # Show first 10
                two_fa = "✓" if user.get('two_factor_enabled') else "✗"
                print(f"  - {user['username']} ({user.get('name', 'N/A')}) [2FA: {two_fa}]")
            if len(snapshot['users']) > 10:
                print(f"  ... and {len(snapshot['users']) - 10} more")

            print("\n" + "=" * 60)
        else:
            # Pretty print
            print(json.dumps(snapshot, indent=2, default=str))

        db.close()

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


def cmd_test(args):
    """Test GitLab connection."""
    config = load_config()
    setup_logging(config['log_level'])
    validate_config(config)

    logger = logging.getLogger(__name__)

    try:
        from .gitlab_client import GitLabClient

        logger.info("Testing GitLab connection...")
        client = GitLabClient(config['gitlab_url'], config['gitlab_token'])

        test_result = client.test_connection()

        if test_result.get('authenticated'):
            logger.info("✓ Connection successful!")
            logger.info(f"  Username: {test_result['username']}")
            logger.info(f"  Name: {test_result.get('name', 'N/A')}")
            logger.info(f"  Email: {test_result.get('email', 'N/A')}")
            logger.info(f"  Admin: {test_result.get('is_admin', False)}")
            logger.info(f"  GitLab URL: {test_result['gitlab_url']}")
        else:
            logger.error(f"✗ Connection failed: {test_result.get('error')}")
            sys.exit(1)

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="GitLab Connector - Fetch and snapshot GitLab organization data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.cli fetch              # Fetch data from GitLab
  python -m src.cli snapshot           # Display snapshot summary
  python -m src.cli snapshot --format json  # Output full JSON
  python -m src.cli test               # Test GitLab connection
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Fetch command
    parser_fetch = subparsers.add_parser('fetch', help='Fetch data from GitLab and store in database')
    parser_fetch.set_defaults(func=cmd_fetch)

    # Snapshot command
    parser_snapshot = subparsers.add_parser('snapshot', help='Display stored data snapshot')
    parser_snapshot.add_argument(
        '--format',
        choices=['summary', 'json', 'pretty'],
        default='summary',
        help='Output format (default: summary)'
    )
    parser_snapshot.set_defaults(func=cmd_snapshot)

    # Test command
    parser_test = subparsers.add_parser('test', help='Test GitLab connection')
    parser_test.set_defaults(func=cmd_test)

    # Parse args
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Execute command
    args.func(args)


if __name__ == '__main__':
    main()
