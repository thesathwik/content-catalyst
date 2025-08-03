# Content Catalyst AI - Makefile
# Automation for development, testing, and deployment

.PHONY: help install test run-api run-dashboard retrain retrain-quick retrain-extensive retrain-status retrain-test clean

# Default target
help:
	@echo "Content Catalyst AI - Available Commands:"
	@echo ""
	@echo "Installation:"
	@echo "  install          Install all dependencies"
	@echo "  install-ml       Install ML dependencies for retraining"
	@echo ""
	@echo "Development:"
	@echo "  test             Run all tests"
	@echo "  test-retrain     Test retraining system"
	@echo ""
	@echo "Running:"
	@echo "  run-api          Start the FastAPI server"
	@echo "  run-dashboard    Start the Streamlit dashboard"
	@echo ""
	@echo "Retraining:"
	@echo "  retrain          Run standard LoRA fine-tuning"
	@echo "  retrain-quick    Run quick training for testing"
	@echo "  retrain-extensive Run extensive training for quality"
	@echo "  retrain-status   Show retraining status"
	@echo "  retrain-test     Test retraining components"
	@echo ""
	@echo "Maintenance:"
	@echo "  clean            Clean up temporary files"
	@echo "  setup-models     Download and setup models"

# Installation
install:
	pip install -r requirements.txt

install-ml:
	pip install torch transformers peft datasets evaluate accelerate bitsandbytes

# Quality Assurance (Optional)
lint:
	python -m flake8 app/ cli/ scripts/ --max-line-length=100

type-check:
	python -m mypy app/ cli/ scripts/ --ignore-missing-imports

security-check:
	python -m bandit -r app/ cli/ scripts/ -f json

# Running services
run-api:
	python start_api.py

run-dashboard:
	python start_dashboard.py

# CLI Commands
cli-help:
	python cli/launcher.py help

cli-status:
	python cli/launcher.py status

cli-interactive:
	python cli/launcher.py interactive

# Content Commands
content-generate:
	python cli/launcher.py content generate -t "Sample Topic" -y article -l 500

content-atomize:
	python cli/launcher.py content atomize sample.txt -p twitter linkedin

# Brand Commands
brand-learn:
	python cli/launcher.py brand learn -n "Company" -u "https://company.com"

brand-list:
	python cli/launcher.py brand list

# Market Commands
market-analyze:
	python cli/launcher.py market analyze -c "Competitor" -u "https://competitor.com"

market-insights:
	python cli/launcher.py market insights -d 7

# Dashboard Commands
dashboard-show:
	python cli/launcher.py dashboard show

dashboard-live:
	python cli/launcher.py dashboard live -r 30

dashboard-analytics:
	python cli/launcher.py dashboard analytics -d 30

dashboard-health:
	python cli/launcher.py dashboard system-health

# Retraining commands
retrain:
	python cli/launcher.py retrain train --config standard --days 30 --evaluate

retrain-quick:
	python cli/launcher.py retrain train --config quick --days 7 --force

retrain-extensive:
	python cli/launcher.py retrain train --config extensive --days 60 --evaluate

retrain-status:
	python cli/launcher.py retrain status

retrain-stats:
	python cli/launcher.py retrain stats --days 30

retrain-test:
	python cli/launcher.py retrain test

# Model setup
setup-models:
	python scripts/setup_models.py

# Validation
validate-config:
	python cli/retrain_cli.py validate-config

# Cleanup
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf logs/*.log

# Development workflow
dev-setup: install install-ml setup-models validate-config

dev-test: test test-retrain

# Production deployment
prod-deploy:
	python deploy.py

deploy-docker:
	docker-compose up -d

deploy-systemd:
	sudo cp content-catalyst-ai.service /etc/systemd/system/
	sudo systemctl daemon-reload
	sudo systemctl enable content-catalyst-ai
	sudo systemctl start content-catalyst-ai

deploy-simple:
	pip install -r requirements.txt
	python scripts/setup_models.py
	./start_all.sh
