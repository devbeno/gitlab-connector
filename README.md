# GitLab Connector

[![Tests](https://github.com/devbeno/gitlab-connector/actions/workflows/test.yml/badge.svg)](https://github.com/devbeno/gitlab-connector/actions/workflows/test.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)](https://www.docker.com/)

A lightweight connector that fetches enterprise-level configuration and organizational data from GitLab, normalizes it, and stores it in a local SQLite database. Provides both **CLI** and **REST API** interfaces.

**Note:** Originally designed for Slack, this project was pivoted to GitLab because GitLab's FREE tier provides full API access to enterprise-level data without requiring expensive enterprise plans (unlike Slack Business Plus which requires Enterprise Grid for admin APIs).

---

## Architecture

```
┌─────────────┐
│   GitLab    │
│     API     │
└──────┬──────┘
       │
       ├─ Groups & Subgroups
       ├─ Projects
       ├─ Users
       ├─ Members (Group & Project)
       └─ Protected Branches
       │
       ▼
┌──────────────────┐
│  GitLab Client   │  ← Handles API authentication & fetching
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│    Connector     │  ← Orchestrates fetch & storage
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  SQLite Database │  ← Normalized data storage (7 tables)
└──────────────────┘
         │
         ▼
┌──────────────────┐
│   CLI / Snapshot │  ← Display & export data
└──────────────────┘
```

### Components

- **`src/gitlab_client.py`** - GitLab API wrapper using `python-gitlab` library
- **`src/database.py`** - SQLite schema (7 tables) and CRUD operations
- **`src/connector.py`** - Main orchestrator (fetch → normalize → store)
- **`src/cli.py`** - Command-line interface (fetch, snapshot, test commands)
- **`src/api.py`** - FastAPI REST API server with `/snapshot` endpoint

---

## Setup & Run

### Prerequisites

- Python 3.11+ (or just Docker)
- GitLab account (gitlab.com or self-hosted)
- Personal Access Token with `read_api`, `read_user`, and `read_repository` scopes

### Step 1: Clone and Configure

```bash
# Navigate to project
cd /path/to/project

# Create environment file
cp .env.example .env
```

### Step 2: Create GitLab Token

1. Go to https://gitlab.com/-/profile/personal_access_tokens
2. Create token with these scopes:
   - ✅ `read_api`
   - ✅ `read_user`
   - ✅ `read_repository`
3. Copy the token (starts with `glpat-`)

### Step 3: Edit `.env` File

```bash
# Required
GITLAB_TOKEN=glpat-your-token-here
GITLAB_URL=https://gitlab.com

# Optional: Specific groups to fetch (comma-separated)
GITLAB_GROUPS=my-group,another-group/subgroup

# Or fetch all accessible groups
GITLAB_FETCH_ALL_GROUPS=true

# Database path
DATABASE_PATH=./data/gitlab_connector.db

# Logging level
LOG_LEVEL=INFO

# API Authentication (for REST API)
# Generate secure key: python -c "import secrets; print(secrets.token_urlsafe(32))"
API_KEY=your-secure-api-key-here
```

**Generate a secure API key:**
```bash
# On your local machine (not in Docker):
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Docker Instructions

### Build Docker Image

```bash
make build
```

This builds a Docker image named `gitlab-connector` with all dependencies installed.

### Run Commands

```bash
# Test GitLab connection
make test

# Fetch data from GitLab
make fetch

# Display data snapshot
make snapshot
```

---

## Make Commands Reference

All available commands with explanations:

### Setup Commands

| Command | Description |
|---------|-------------|
| `make help` | Display all available commands with descriptions |
| `make setup` | Install Python dependencies locally (without Docker) |
| `make build` | Build Docker image with all dependencies |

### Docker Commands (Recommended)

| Command | Description |
|---------|-------------|
| `make test` | Test GitLab API connection and authentication |
| `make fetch` | Fetch all data from GitLab and store in SQLite database |
| `make snapshot` | Display stored data summary (groups, projects, users, statistics) |
| `make run` | Run connector with default action (fetch) |
| `make api` | Start REST API server on http://localhost:8000 (interactive docs at /docs) |
| `make api-stop` | Stop running API server |

### Local Commands (No Docker)

| Command | Description |
|---------|-------------|
| `make local-test` | Test GitLab connection locally (requires `make setup` first) |
| `make local-fetch` | Fetch data locally without Docker |
| `make local-snapshot` | Display snapshot locally |
| `make local-api` | Start REST API server locally on http://localhost:8000 |

### Testing Commands

| Command | Description |
|---------|-------------|
| `make tests` | Run all automated tests in Docker (60 tests) |
| `make test-coverage` | Run tests with coverage report in Docker |
| `make local-tests` | Run tests locally (requires dependencies installed) |
| `make local-test-coverage` | Run tests with coverage locally |

### Utility Commands

| Command | Description |
|---------|-------------|
| `make clean` | Remove Docker images (data is preserved in `./data/`) |
| `make logs` | View Docker container logs (if running in background) |

---

## Database Schema

SQLite database with **7 normalized tables**:

### 1. **groups**
Stores GitLab groups and subgroups.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | GitLab group ID (primary key) |
| name | TEXT | Group name |
| full_path | TEXT | Full hierarchical path (unique) |
| visibility | TEXT | public / internal / private |
| parent_id | INTEGER | Parent group ID (null if top-level) |
| created_at | TIMESTAMP | Creation date |
| raw_data | TEXT | Full JSON response |

### 2. **projects**
Stores GitLab projects/repositories.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Project ID (primary key) |
| name | TEXT | Project name |
| full_path | TEXT | Full namespace path (unique) |
| visibility | TEXT | public / internal / private |
| namespace_id | INTEGER | Parent group ID (foreign key) |
| default_branch | TEXT | Main branch name |
| ci_enabled | BOOLEAN | CI/CD enabled |
| only_allow_merge_if_pipeline_succeeds | BOOLEAN | Require CI to pass |
| approvals_before_merge | INTEGER | Required MR approvals |
| star_count | INTEGER | Number of stars |

### 3. **users**
Stores GitLab users with security settings.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | User ID (primary key) |
| username | TEXT | Unique username |
| email | TEXT | Email address |
| state | TEXT | active / blocked |
| is_admin | BOOLEAN | Admin privileges |
| **two_factor_enabled** | BOOLEAN | **2FA status (security compliance)** |

### 4. **group_members**
Group membership and access levels.

| Column | Type | Description |
|--------|------|-------------|
| group_id | INTEGER | Group ID (foreign key) |
| user_id | INTEGER | User ID (foreign key) |
| access_level | INTEGER | 10=Guest, 20=Reporter, 30=Developer, 40=Maintainer, 50=Owner |
| access_level_name | TEXT | Human-readable role name |
| expires_at | TIMESTAMP | Membership expiration (null if permanent) |

Primary key: `(group_id, user_id)`

### 5. **project_members**
Project membership and access levels.

Similar structure to `group_members` but for project-level access.

Primary key: `(project_id, user_id)`

### 6. **protected_branches**
Branch protection rules (security policies).

| Column | Type | Description |
|--------|------|-------------|
| project_id | INTEGER | Project ID (foreign key) |
| name | TEXT | Branch name pattern (e.g., "main", "release-*") |
| push_access_levels | TEXT | Who can push (JSON array) |
| merge_access_levels | TEXT | Who can merge (JSON array) |
| allow_force_push | BOOLEAN | Force push allowed |
| code_owner_approval_required | BOOLEAN | Require code owner approval |

Primary key: `(project_id, name)`

### 7. **fetch_metadata**
Tracks fetch operations for auditing.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Auto-increment primary key |
| fetch_time | TIMESTAMP | When fetch occurred |
| status | TEXT | success / error |
| groups_fetched | INTEGER | Number of groups fetched |
| projects_fetched | INTEGER | Number of projects fetched |
| users_fetched | INTEGER | Number of users fetched |
| duration_seconds | REAL | How long fetch took |
| error_message | TEXT | Error details (if failed) |

---

## Usage Examples

### Basic Workflow (CLI)

```bash
# 1. Test connection first
make test

# Output:
# ✓ Connected as: your-username
# ✓ Name: Your Name
# ✓ Email: your.email@example.com

# 2. Fetch data
make fetch

# Output:
# ✓ Fetched 5 groups
# ✓ Fetched 23 projects
# ✓ Fetched 15 users
# ✓ Duration: 12.3 seconds

# 3. View snapshot
make snapshot

# Output:
# === GitLab Snapshot ===
# Groups: 5
# Projects: 23
# Users: 15
# Users with 2FA: 10 (66.7%)
```

### Snapshot Format Options

```bash
# Summary view (default)
make snapshot

# Full JSON output (use local command)
make local-snapshot --format json

# Direct database queries
sqlite3 data/gitlab_connector.db "SELECT username, two_factor_enabled FROM users;"
sqlite3 data/gitlab_connector.db "SELECT full_path, visibility FROM projects;"
```

---

## REST API Usage

### API Authentication

The API uses **API Key authentication** for security. All `/snapshot` requests require a valid API key.

**Setup:**
1. Generate a secure API key (on your local machine):
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. Add it to your `.env` file:
   ```bash
   API_KEY=your-generated-key-here
   ```

3. Include the key in requests via `X-API-Key` header:
   ```bash
   curl -H "X-API-Key: your-key-here" http://localhost:8000/snapshot
   ```

**Note:** If `API_KEY` is not set in `.env`, authentication is disabled (not recommended for production).

### Start API Server

```bash
# Start API server in Docker
make api

# Output:
# Starting API server on http://localhost:8000
# API Documentation: http://localhost:8000/docs
# Press Ctrl+C to stop
```

The API server runs on port **8000** and provides interactive documentation at `/docs`.

### API Endpoints

#### `GET /` - Root
Returns API information and available endpoints.

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/

# Response:
{
  "name": "GitLab Connector API",
  "version": "1.0.0",
  "endpoints": {
    "/snapshot": "Get latest GitLab snapshot data",
    "/health": "Health check endpoint"
  }
}
```

#### `GET /health` - Health Check
Check API and database status.

```bash
curl -H "X-API-Key: your-api-key" http://localhost:8000/health

# Response:
{
  "status": "healthy",
  "database_exists": true,
  "database_path": "./data/gitlab_connector.db"
}
```

#### `GET /snapshot` - Get Snapshot
Retrieve complete GitLab snapshot data (**requires authentication**).

```bash
# With authentication (recommended)
curl -H "X-API-Key: your-api-key" http://localhost:8000/snapshot

# Response:
{
  "snapshot_time": "2023-12-03T10:30:00",
  "groups": [
    {
      "id": 12345,
      "name": "my-group",
      "full_path": "my-group",
      "visibility": "private"
    }
  ],
  "projects": [
    {
      "id": 67890,
      "name": "my-project",
      "full_path": "my-group/my-project",
      "visibility": "private",
      "default_branch": "main"
    }
  ],
  "users": [
    {
      "id": 111,
      "username": "john.doe",
      "email": "john@example.com",
      "two_factor_enabled": true
    }
  ],
  "statistics": {
    "total_groups": 5,
    "total_projects": 23,
    "total_users": 15,
    "users_with_2fa": 10
  }
}
```

### Using the API with Other Tools

```bash
# Set API key as variable for convenience
export API_KEY="your-api-key-here"

# Using jq to filter data
curl -s -H "X-API-Key: $API_KEY" http://localhost:8000/snapshot | jq '.statistics'

# Get users without 2FA
curl -s -H "X-API-Key: $API_KEY" http://localhost:8000/snapshot | jq '.users[] | select(.two_factor_enabled == false)'

# Get public projects
curl -s -H "X-API-Key: $API_KEY" http://localhost:8000/snapshot | jq '.projects[] | select(.visibility == "public")'

# Save snapshot to file
curl -s -H "X-API-Key: $API_KEY" http://localhost:8000/snapshot > snapshot.json

# Using Python (locally)
# import requests
# headers = {"X-API-Key": "your-api-key-here"}
# response = requests.get('http://localhost:8000/snapshot', headers=headers)
# data = response.json()
# print(f"Total users: {data['statistics']['total_users']}")
```

### API Server Commands

```bash
# Start API in Docker
make api

# Start API locally (requires dependencies)
make local-api

# Stop API server
make api-stop

# Or manually:
docker stop gitlab-connector-api
```

---

## Testing

This project has **71 automated tests** with **86% code coverage**.

### Run Tests

```bash
# Run all tests in Docker
make tests

# Run with coverage report
make test-coverage
```

### Test Coverage

```
Name                   Stmts   Miss  Cover
------------------------------------------
src/__init__.py            1      0   100%
src/api.py                67      3    96%
src/cli.py               160     53    67%
src/connector.py          88      0   100%
src/database.py           79      0   100%
src/gitlab_client.py     142     18    87%
------------------------------------------
TOTAL                    537     74    86%

71 passed in 1.04s
```

**Test files:**
- `tests/test_database.py` - 13 tests (database operations)
- `tests/test_gitlab_client.py` - 30 tests (API client, error handling)
- `tests/test_connector.py` - 12 tests (orchestration, deduplication)
- `tests/test_cli.py` - 12 tests (CLI commands)
- `tests/test_api.py` - 11 tests (REST API endpoints, authentication)

---

## What I'd Improve With More Time

### High Priority

1. **Progress Indicators**
   - Add progress bars for long-running fetches (using `tqdm`)
   - Real-time statistics showing what's being fetched
   - Estimated time remaining for large organizations

2. **Incremental Updates**
   - Only fetch changed data since last run
   - Use `updated_at` timestamps to detect changes
   - Significantly faster for subsequent fetches

3. **Better Error Recovery**
   - Retry failed API calls with exponential backoff
   - Continue partial fetch and report what failed
   - Save partial results even if fetch fails midway

### Medium Priority

4. **Advanced Filtering & Queries**
   - CLI commands to query specific data:
     - `snapshot --users-without-2fa` - Security audit
     - `snapshot --projects-public` - Visibility audit
     - `snapshot --users-admin` - Admin list
   - Filter by group, project, date range

5. **Comparison Mode**
   - Compare two snapshots to see what changed
   - Highlight new/removed users, permission changes
   - Useful for compliance and security audits

6. **Export Enhancements**
   - CSV export for Excel analysis
   - Compliance report generation (PDF)
   - Security posture summary

### Low Priority (Nice to Have)

7. **Web Dashboard**
   - Browse data via web UI instead of CLI
   - Interactive filtering and search
   - Visualizations (charts, graphs)

8. **Scheduled Fetching**
   - Cron job support for automatic daily/weekly fetches
   - Webhook support for real-time updates
   - Email/Slack notifications on changes

9. **Multi-Instance Support**
   - Fetch from multiple GitLab instances (gitlab.com + self-hosted)
   - Consolidated view across instances
   - Compare configurations between instances

10. **Historical Tracking**
    - Store snapshots over time (not just latest)
    - View history of changes (who was added/removed when)
    - Audit trail for compliance requirements

### Performance Improvements

11. **Pagination Optimization**
    - Better handling for organizations with 1000s of projects
    - Parallel fetching for independent resources
    - Rate limit management with automatic throttling

12. **Database Indexing**
    - Add indexes on frequently queried fields
    - Optimize join queries for member lookups
    - Full-text search on project names/descriptions

---

## Design Choices

### Why GitLab Over Slack?

**Original plan:** Slack connector
**Problem:** Slack admin APIs (channels, DLP settings) require Enterprise Grid ($$$)
**Solution:** Pivoted to GitLab - FREE tier has full API access

### Why SQLite?

- ✅ Zero configuration (no separate database server)
- ✅ Perfect for snapshots (read-heavy workload)
- ✅ Portable (single file, easy to backup)
- ✅ Docker-friendly (no networking needed)

### Why Both CLI and HTTP API?

- ✅ **CLI** for operations (fetch, test) - simpler, task-oriented
- ✅ **HTTP API** for data access (snapshot) - easier integration with other tools
- ✅ FastAPI provides automatic interactive documentation at `/docs`
- ✅ Both use the same underlying database

### Why Normalized Schema?

- ✅ Queryable with SQL
- ✅ Typed fields with relationships
- ✅ Still stores raw JSON for reference
- ✅ Supports joins (users → members → projects)

---

## Project Structure

```
.
├── README.md                 # This file
├── GITLAB_SETUP.md          # GitLab token setup guide
├── task.md                  # Original task requirements
├── Dockerfile               # Docker container definition
├── Makefile                 # Command shortcuts
├── requirements.txt         # Python dependencies
├── pytest.ini               # Test configuration
├── .env.example             # Environment variables template
├── .gitignore              # Git ignore rules
├── src/
│   ├── __init__.py         # Package initialization
│   ├── api.py              # FastAPI REST API server
│   ├── cli.py              # CLI interface
│   ├── connector.py        # Main orchestrator
│   ├── gitlab_client.py    # GitLab API client
│   └── database.py         # SQLite handler
├── tests/
│   ├── conftest.py         # Pytest fixtures
│   ├── test_api.py         # API endpoint tests
│   ├── test_database.py    # Database tests
│   ├── test_gitlab_client.py # API client tests
│   ├── test_connector.py   # Connector tests
│   └── test_cli.py         # CLI tests
└── data/
    └── gitlab_connector.db  # SQLite database (created on first run)
```

---

## Troubleshooting

### "401 Unauthorized"
- Check `GITLAB_TOKEN` in `.env`
- Verify token has `read_api` scope
- Ensure token hasn't expired

### "403 Forbidden"
- You don't have permission to access that resource
- Use an account with Owner/Maintainer role

### "Database locked"
- Close any other connections to the SQLite database
- Only one write operation can happen at a time

### Slow Performance
- Large organizations may take time to fetch
- Consider fetching specific groups only (`GITLAB_GROUPS=my-group`)
- Use `LOG_LEVEL=DEBUG` to see detailed progress

---

## License

MIT License - Feel free to use and modify.

---

**Built with:** Python 3.11, python-gitlab, SQLite, Docker
