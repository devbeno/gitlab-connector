.PHONY: help build up down logs clean test tests fetch snapshot

# Default target
help:
	@echo "GitLab Connector - Available Commands"
	@echo "======================================"
	@echo ""
	@echo "Application:"
	@echo "  make up          - Start entire application (API + Frontend)"
	@echo "  make down        - Stop entire application"
	@echo "  make logs        - View application logs"
	@echo ""
	@echo "Development:"
	@echo "  make build       - Build Docker images"
	@echo "  make clean       - Remove Docker images and containers"
	@echo ""
	@echo "Data Operations:"
	@echo "  make fetch       - Fetch data from GitLab"
	@echo "  make snapshot    - Display data snapshot"
	@echo "  make test        - Test GitLab connection"
	@echo ""
	@echo "Testing:"
	@echo "  make tests       - Run all tests (backend + frontend)"
	@echo ""
	@echo "Note: Ensure .env file exists before running commands"

# Build all Docker images
build:
	@echo "Building Docker images..."
	docker-compose build
	@echo "✓ All images built successfully"

# Start entire application (API + Frontend)
up:
	@echo "Starting GitLab Connector..."
	@echo "Frontend: http://localhost:3000"
	@echo "API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"
	@echo ""
	@echo "Press Ctrl+C to stop"
	docker-compose up

# Stop entire application
down:
	@echo "Stopping GitLab Connector..."
	docker-compose down
	@echo "✓ Application stopped"

# View logs
logs:
	@echo "Viewing application logs (Ctrl+C to exit)..."
	docker-compose logs -f

# Clean up Docker resources
clean:
	@echo "Cleaning up Docker resources..."
	docker-compose down -v --rmi all 2>/dev/null || true
	rm -rf data/
	@echo "✓ Cleaned up containers, images, volumes, and database"

# Fetch data from GitLab
fetch:
	@echo "Fetching data from GitLab..."
	docker-compose run --rm api python -m src.cli fetch

# Display data snapshot
snapshot:
	@echo "Displaying data snapshot..."
	docker-compose run --rm api python -m src.cli snapshot

# Test GitLab connection
test:
	@echo "Testing GitLab connection..."
	docker-compose run --rm api python -m src.cli test

# Run all tests (backend + frontend)
tests:
	@echo "Running all tests..."
	@echo ""
	@echo "=== Backend Tests ==="
	docker-compose run --rm api pytest -v
	@echo ""
	@echo "=== Frontend Tests ==="
	docker-compose run --rm frontend npm test -- --run
	@echo ""
	@echo "✓ All tests completed"
