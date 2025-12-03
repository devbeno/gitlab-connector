.PHONY: help build run fetch snapshot test clean setup tests test-coverage local-tests local-test-coverage api local-api api-stop

# Default target
help:
	@echo "GitLab Connector - Available Commands"
	@echo "======================================"
	@echo ""
	@echo "Setup:"
	@echo "  make setup       - Install Python dependencies locally"
	@echo "  make build       - Build Docker image"
	@echo ""
	@echo "Docker Commands:"
	@echo "  make run         - Run connector in Docker (fetch data)"
	@echo "  make fetch       - Fetch data from GitLab (Docker)"
	@echo "  make snapshot    - Display data snapshot (Docker)"
	@echo "  make test        - Test GitLab connection (Docker)"
	@echo "  make api         - Start API server in Docker (http://localhost:8000)"
	@echo "  make api-stop    - Stop running API server"
	@echo ""
	@echo "Local Commands:"
	@echo "  make local-fetch    - Fetch data locally (no Docker)"
	@echo "  make local-snapshot - Display snapshot locally"
	@echo "  make local-test     - Test connection locally"
	@echo "  make local-api      - Start API server locally (requires setup first)"
	@echo ""
	@echo "Testing (Docker):"
	@echo "  make tests          - Run all tests in Docker"
	@echo "  make test-coverage  - Run tests with coverage in Docker"
	@echo ""
	@echo "Testing (Local - requires dependencies):"
	@echo "  make local-tests    - Run tests locally"
	@echo "  make local-test-coverage - Run tests with coverage locally"
	@echo ""
	@echo "Utility:"
	@echo "  make clean       - Remove Docker images and data"
	@echo "  make logs        - View Docker logs"
	@echo ""
	@echo "Note: Ensure .env file exists before running commands"

# Setup local environment
setup:
	@echo "Installing dependencies..."
	pip install -r requirements.txt
	@echo "✓ Dependencies installed"
	@echo ""
	@echo "Next steps:"
	@echo "1. Copy .env.example to .env"
	@echo "2. Add your GITLAB_TOKEN to .env"
	@echo "3. Run 'make local-test' to verify connection"

# Build Docker image
build:
	@echo "Building Docker image..."
	docker build -t gitlab-connector .
	@echo "✓ Docker image built successfully"

# Run in Docker (default: fetch)
run: build
	@echo "Running GitLab Connector in Docker..."
	docker run --rm \
		--env-file .env \
		-v $(PWD)/data:/app/data \
		gitlab-connector

# Fetch data in Docker
fetch: build
	@echo "Fetching data from GitLab..."
	docker run --rm \
		--env-file .env \
		-v $(PWD)/data:/app/data \
		gitlab-connector python -m src.cli fetch

# Display snapshot in Docker
snapshot:
	@echo "Displaying data snapshot..."
	docker run --rm \
		--env-file .env \
		-v $(PWD)/data:/app/data \
		gitlab-connector python -m src.cli snapshot

# Test connection in Docker
test: build
	@echo "Testing GitLab connection..."
	docker run --rm \
		--env-file .env \
		gitlab-connector python -m src.cli test

# Local commands (without Docker)
local-fetch:
	@echo "Fetching data locally..."
	python -m src.cli fetch

local-snapshot:
	@echo "Displaying snapshot..."
	python -m src.cli snapshot

local-test:
	@echo "Testing connection..."
	python -m src.cli test

# Clean up
clean:
	@echo "Cleaning up..."
	docker rmi gitlab-connector 2>/dev/null || true
	@echo "✓ Cleaned Docker images"
	@echo ""
	@echo "To also remove data: rm -rf data/"

# View logs
logs:
	docker logs -f gitlab-connector 2>/dev/null || echo "No running container found"

# Run all tests (in Docker)
tests: build
	@echo "Running all tests in Docker..."
	docker run --rm gitlab-connector pytest -v

# Run tests with coverage (in Docker)
test-coverage: build
	@echo "Running tests with coverage in Docker..."
	docker run --rm \
		gitlab-connector pytest --cov=src --cov-report=term

# Run local tests (requires local dependencies)
local-tests:
	@echo "Running tests locally..."
	@echo "Note: Requires 'pip install -r requirements.txt' first"
	pytest -v

# Run local tests with coverage
local-test-coverage:
	@echo "Running tests with coverage locally..."
	pytest --cov=src --cov-report=term

# Start API server (in Docker)
api: build
	@echo "Starting API server on http://localhost:8000"
	@echo "API Documentation: http://localhost:8000/docs"
	@echo "Press Ctrl+C to stop"
	docker run --rm \
		--name gitlab-connector-api \
		--env-file .env \
		-v $(PWD)/data:/app/data \
		-p 8000:8000 \
		gitlab-connector python -m src.api

# Stop API server
api-stop:
	@echo "Stopping API server..."
	docker stop gitlab-connector-api 2>/dev/null || echo "No API server running"

# Start API server locally
local-api:
	@echo "Starting API server locally on http://localhost:8000"
	@echo "API Documentation: http://localhost:8000/docs"
	@echo "Press Ctrl+C to stop"
	python -m src.api
