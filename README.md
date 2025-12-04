# GitLab Connector

[![Tests](https://github.com/devbeno/gitlab-connector/actions/workflows/test.yml/badge.svg)](https://github.com/devbeno/gitlab-connector/actions/workflows/test.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)](https://www.docker.com/)

A full-stack web application that fetches enterprise-level configuration and organizational data from GitLab, normalizes it, and stores it in a local SQLite database. Features multi-user authentication, per-user credentials, and both CLI and REST API interfaces with a modern React frontend.

**Key Features:**
- Multi-user authentication with session management
- Per-user GitLab credentials - each user stores their own token
- One-click data fetching from the web UI
- Interactive dashboard with data visualization
- Modern UI with React, Vite, and Tailwind CSS
- Fully Dockerized - zero local dependencies needed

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
         ├──────────────────┐
         ▼                  ▼
┌──────────────────┐  ┌──────────────────┐
│   CLI / Snapshot │  │  FastAPI Server  │  ← REST API
└──────────────────┘  └────────┬─────────┘
                              │
                              ▼
                      ┌──────────────────┐
                      │  React Frontend  │  ← Web UI
                      │  (Vite + Tailwind)│
                      └──────────────────┘
```

### Backend Components

- **`src/gitlab_client.py`** - GitLab API wrapper using `python-gitlab` library
- **`src/database.py`** - SQLite schema (10 tables) and CRUD operations
- **`src/auth.py`** - User authentication, session management, and credential storage
- **`src/connector.py`** - Main orchestrator (fetch, normalize, store)
- **`src/cli.py`** - Command-line interface (fetch, snapshot, test commands)
- **`src/api.py`** - FastAPI REST API server with authentication and data endpoints

### Frontend Components

- **`frontend/src/App.jsx`** - Main application with routing and navigation
- **`frontend/src/context/AuthContext.jsx`** - Authentication state management and token handling
- **`frontend/src/pages/Register.jsx`** - User registration page
- **`frontend/src/pages/Login.jsx`** - User login page
- **`frontend/src/pages/Config.jsx`** - Configuration page for GitLab credentials
- **`frontend/src/pages/Dashboard.jsx`** - Dashboard with data visualization and fetch functionality
- **`frontend/src/components/ProtectedRoute.jsx`** - Route protection for authenticated pages
- **Tech Stack:** React 18, Vite, Tailwind CSS, React Router, Axios

---

## Setup & Run

### Prerequisites

- Docker and Docker Compose
- GitLab account (gitlab.com or self-hosted)
- Personal Access Token with `read_api`, `read_user`, and `read_repository` scopes

**That's it! No Python, Node.js, or other dependencies needed.**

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

## Quick Start

All you need is Docker and Make. Here's how to get started:

```bash
# 1. Create environment file
cp .env.example .env

# 2. Start the application
make up

# Access the web interface at http://localhost:3000
```

That's it! The first time you visit, you'll need to:

1. **Register an account** - Create your username and password
2. **Login** - Sign in with your credentials
3. **Configure GitLab** - Go to Config page and add your:
   - GitLab URL (usually https://gitlab.com)
   - Personal Access Token (create one at https://gitlab.com/-/profile/personal_access_tokens)
   - GitLab Groups (optional - leave blank to fetch all accessible groups)
4. **Fetch Data** - Click the big "Fetch GitLab Data" button on the dashboard
5. **View Your Data** - Dashboard shows all your GitLab groups, projects, users, and statistics

The application has three main pages:
- **Dashboard** - View your GitLab data with statistics and tables
- **Configuration** - Manage your GitLab credentials
- **Login/Register** - User authentication (sessions last 7 days)

Everything runs in Docker with hot-reload enabled for development.

---

## Make Commands Reference

All commands work through Docker - no local dependencies needed!

### Application

| Command | Description |
|---------|-------------|
| `make up` | Start entire application (API + Frontend) |
| `make down` | Stop entire application |
| `make logs` | View application logs |

### Development

| Command | Description |
|---------|-------------|
| `make build` | Build Docker images |
| `make clean` | Remove Docker images and containers |

### Data Operations

| Command | Description |
|---------|-------------|
| `make fetch` | Fetch data from GitLab |
| `make snapshot` | Display data snapshot |
| `make test` | Test GitLab connection |

### Testing

| Command | Description |
|---------|-------------|
| `make tests` | Run all tests (backend + frontend) |

---

## Database Schema

SQLite database with **10 normalized tables**:

### Authentication Tables

### 1. **app_users**
Stores application users for multi-user authentication.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | User ID (primary key, auto-increment) |
| username | TEXT | Unique username |
| email | TEXT | Unique email address |
| password_hash | TEXT | Hashed password (SHA-256 with salt) |
| created_at | TIMESTAMP | Account creation date |
| last_login_at | TIMESTAMP | Last login timestamp |
| is_active | BOOLEAN | Account status (active/inactive) |

### 2. **user_gitlab_credentials**
Stores per-user GitLab credentials.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Credential ID (primary key) |
| user_id | INTEGER | User ID (foreign key to app_users) |
| gitlab_url | TEXT | GitLab instance URL |
| gitlab_token | TEXT | GitLab Personal Access Token (encrypted) |
| gitlab_groups | TEXT | Comma-separated list of groups to fetch |
| created_at | TIMESTAMP | When credentials were added |
| updated_at | TIMESTAMP | Last update timestamp |

### 3. **sessions**
Stores user authentication sessions.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Session ID (primary key) |
| token | TEXT | Unique session token (32 bytes, URL-safe) |
| user_id | INTEGER | User ID (foreign key to app_users) |
| created_at | TIMESTAMP | Session creation time |
| expires_at | TIMESTAMP | Session expiration time (7 days from creation) |

### GitLab Data Tables

### 4. **groups**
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

### 5. **projects**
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

### 6. **users**
Stores GitLab users with security settings.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | User ID (primary key) |
| username | TEXT | Unique username |
| email | TEXT | Email address |
| state | TEXT | active / blocked |
| is_admin | BOOLEAN | Admin privileges |
| two_factor_enabled | BOOLEAN | 2FA status (important for security compliance) |

### 7. **group_members**
Group membership and access levels.

| Column | Type | Description |
|--------|------|-------------|
| group_id | INTEGER | Group ID (foreign key) |
| user_id | INTEGER | User ID (foreign key) |
| access_level | INTEGER | 10=Guest, 20=Reporter, 30=Developer, 40=Maintainer, 50=Owner |
| access_level_name | TEXT | Human-readable role name |
| expires_at | TIMESTAMP | Membership expiration (null if permanent) |

Primary key: `(group_id, user_id)`

### 8. **project_members**
Project membership and access levels.

Similar structure to `group_members` but for project-level access.

Primary key: `(project_id, user_id)`

### 9. **protected_branches**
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

### 10. **fetch_metadata**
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

### Web Application Workflow

```bash
# 1. Start the application
make up
```

Open http://localhost:3000 in your browser:

1. **First Time Setup**
   - Click "Create one" to register a new account
   - Enter your username, email, and password
   - After registration, you'll be redirected to login

2. **Login**
   - Enter your credentials
   - Sessions last 7 days (you'll stay logged in)

3. **Configure GitLab Credentials**
   - Click "Configuration" in the navigation
   - Add your GitLab URL (e.g., https://gitlab.com)
   - Add your Personal Access Token
   - Optionally specify groups to fetch (leave blank for all)
   - Click "Save Configuration"

4. **Fetch and View Data**
   - Go to "Dashboard"
   - Click "Fetch GitLab Data" button
   - Wait while data is fetched (progress shown)
   - View your groups, projects, users in interactive tables
   - See statistics: total groups, projects, users, 2FA coverage

5. **Stop the application when done**
   ```bash
   make down
   ```

### CLI Data Operations

```bash
# Test connection
make test

# Output:
# ✓ Connected as: your-username
# ✓ Name: Your Name
# ✓ Email: your.email@example.com

# Fetch data
make fetch

# Output:
# ✓ Fetched 5 groups
# ✓ Fetched 23 projects
# ✓ Fetched 15 users
# ✓ Duration: 12.3 seconds

# View snapshot
make snapshot

# Output:
# === GitLab Snapshot ===
# Groups: 5
# Projects: 23
# Users: 15
# Users with 2FA: 10 (66.7%)
```

### Direct Database Queries

```bash
# Access SQLite database directly
sqlite3 data/gitlab_connector.db "SELECT username, two_factor_enabled FROM users;"
sqlite3 data/gitlab_connector.db "SELECT full_path, visibility FROM projects;"
```

---

## REST API Usage

The API is automatically available when you run `make up` at **http://localhost:8000**.

### API Authentication

The API uses **API Key authentication** for security. All `/snapshot` requests require a valid API key.

**Setup:**
1. Generate a secure API key:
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

The API provides interactive documentation at **http://localhost:8000/docs**.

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
```

---

## Testing

This project has **105 automated tests** (71 backend + 34 frontend) with comprehensive coverage.

### Run Tests

```bash
# Run all tests (backend + frontend) in Docker
make tests
```

### Test Coverage

**Backend Tests (71 tests, 86% coverage):**
- Database operations (13 tests)
- API client and error handling (30 tests)
- Orchestration and deduplication (12 tests)
- CLI commands (12 tests)
- REST API endpoints and authentication (11 tests)

**Frontend Tests (34 tests):**
- App component - navigation, routing (4 tests)
- Config page - form handling, localStorage, API calls (11 tests)
- Dashboard - data loading, error handling, display (19 tests)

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
├── Dockerfile               # Backend Docker container
├── docker-compose.yml       # Full stack orchestration
├── Makefile                 # Command shortcuts
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variables template
│
├── src/                     # Backend source code
│   ├── api.py              # FastAPI REST API server
│   ├── cli.py              # CLI interface
│   ├── connector.py        # Main orchestrator
│   ├── gitlab_client.py    # GitLab API client
│   └── database.py         # SQLite handler
│
├── tests/                   # Backend tests
│   ├── test_api.py         # API endpoint tests (11 tests)
│   ├── test_database.py    # Database tests (13 tests)
│   ├── test_gitlab_client.py # API client tests (30 tests)
│   ├── test_connector.py   # Connector tests (12 tests)
│   └── test_cli.py         # CLI tests (12 tests)
│
├── frontend/                # Frontend application
│   ├── Dockerfile          # Frontend Docker container
│   ├── package.json        # Node.js dependencies
│   ├── vite.config.js      # Vite configuration
│   ├── tailwind.config.js  # Tailwind CSS configuration
│   ├── src/
│   │   ├── App.jsx         # Main application
│   │   ├── App.test.jsx    # App tests (4 tests)
│   │   ├── pages/
│   │   │   ├── Config.jsx  # Configuration page
│   │   │   ├── Config.test.jsx # Config tests (11 tests)
│   │   │   ├── Dashboard.jsx # Dashboard page
│   │   │   └── Dashboard.test.jsx # Dashboard tests (19 tests)
│   │   └── test/
│   │       └── setup.js    # Test environment setup
│   └── public/             # Static assets
│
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
