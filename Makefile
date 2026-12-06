.PHONY: run test demo docker-build docker-run clean

# One-command execution: builds and runs sample evaluation
run: demo

# Run sample evaluation on all bond types
demo:
	python3 -m src.cli

# Start the web dashboard (interactive UI)
serve:
	python3 -m uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload

# Run full test suite
test:
	python3 -m pytest tests/ -v

# Docker commands
docker-build:
	docker build -t yubi-bond-engine .

docker-run: docker-build
	@echo "Starting Yubi Bond Pricing Engine..."
	@echo "Dashboard: http://localhost:8000"
	@echo "API Docs:  http://localhost:8000/docs"
	docker run -p 8000:8000 yubi-bond-engine

# Install dependencies locally
install:
	pip3 install -r requirements.txt

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null; true
