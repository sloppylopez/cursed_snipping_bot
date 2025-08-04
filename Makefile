.PHONY: help install install-dev test lint format clean build run-testnet run-live docs

# Default target
help:
	@echo "Snipper Bot - Available commands:"
	@echo ""
	@echo "Installation:"
	@echo "  install      - Install the package in development mode"
	@echo "  install-dev  - Install with development dependencies"
	@echo ""
	@echo "Development:"
	@echo "  test         - Run tests"
	@echo "  lint         - Run linting checks"
	@echo "  format       - Format code with black"
	@echo "  clean        - Clean build artifacts"
	@echo ""
	@echo "Building:"
	@echo "  build        - Build the package"
	@echo ""
	@echo "Running:"
	@echo "  run-testnet  - Run bot in testnet mode"
	@echo "  run-live     - Run bot in live mode (BE CAREFUL!)"
	@echo ""
	@echo "Documentation:"
	@echo "  docs         - Build documentation"

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

# Development
test:
	pytest tests/ -v

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/
	isort src/ tests/

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Building
build:
	python -m build

# Running
run-testnet:
	python main.py --testnet

run-live:
	@echo "⚠️  WARNING: This will run the bot with REAL MONEY!"
	@echo "   Make sure you have configured your API keys and tested thoroughly!"
	@read -p "   Are you sure you want to continue? (yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		python main.py --live; \
	else \
		echo "❌ Bot startup cancelled"; \
	fi

# Documentation
docs:
	cd docs && make html

# Quick setup for new developers
setup-dev: install-dev
	@echo "✅ Development environment setup complete!"
	@echo ""
	@echo "Next steps:"
	@echo "1. Copy .env.example to .env and configure your API keys"
	@echo "2. Run 'make run-testnet' to test the bot"
	@echo "3. Run 'make test' to run the test suite"
	@echo "4. Run 'make lint' to check code quality" 