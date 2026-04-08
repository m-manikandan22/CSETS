.PHONY: help install run test docker-build docker-run docker-stop clean lint format

help:
	@echo "Customer Support Environment - Available Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install       - Install dependencies"
	@echo "  make venv          - Create virtual environment"
	@echo ""
	@echo "Development:"
	@echo "  make run           - Run FastAPI server"
	@echo "  make inference     - Run inference script"
	@echo "  make test          - Run tests"
	@echo "  make lint          - Run linting"
	@echo "  make format        - Format code"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-run    - Run Docker container"
	@echo "  make docker-stop   - Stop Docker container"
	@echo "  make docker-clean  - Remove Docker image"
	@echo ""
	@echo "Utility:"
	@echo "  make clean         - Clean up temporary files"
	@echo "  make healthcheck   - Check server health"

venv:
	python3.10 -m venv venv
	@echo "Virtual environment created. Activate with: source venv/bin/activate"

install: venv
	. venv/bin/activate && pip install -r requirements.txt
	@echo "Dependencies installed"

run:
	uvicorn server.app:app --host 0.0.0.0 --port 8000 --reload

inference:
	python inference.py

test:
	pytest test_environment.py -v

test-coverage:
	pytest test_environment.py --cov=server --cov-report=html --cov-report=term

lint:
	python -m flake8 . --max-line-length=100 --exclude=venv,build,dist

format:
	python -m black . --exclude=venv

docker-build:
	docker build -t customer-support-env:latest ./server

docker-run:
	docker run -d --name customer-support-env -p 8000:8000 customer-support-env:latest

docker-stop:
	docker stop customer-support-env
	docker rm customer-support-env

docker-clean: docker-stop
	docker rmi customer-support-env:latest

docker-compose-up:
	docker-compose up -d

docker-compose-down:
	docker-compose down

docker-logs:
	docker-compose logs -f customer-support-env

healthcheck:
	curl -s http://localhost:8000/health | python -m json.tool

api-docs:
	@echo "API documentation available at: http://localhost:8000/docs"

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf build dist *.egg-info

.DEFAULT_GOAL := help
