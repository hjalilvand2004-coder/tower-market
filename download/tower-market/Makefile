.PHONY: install-backend install-frontend run-backend dev-frontend build-frontend test seed migrate up down clean

install-backend:
	cd backend && pip install -r requirements.txt

install-frontend:
	cd frontend && npm install

run-backend:
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

build-frontend:
	cd frontend && npm run build

test:
	cd backend && pytest -q

seed:
	cd backend && python -m app.seed

migrate:
	cd backend && alembic upgrade head

up:
	docker compose up -d --build

down:
	docker compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
