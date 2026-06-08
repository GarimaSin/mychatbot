.PHONY: setup up down logs restart clean smoke

setup:
	cp -n .env.example .env || true
	@echo "Edit .env and set OPENAI_API_KEY before running make up"

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f api worker frontend

restart:
	docker compose restart api worker frontend

clean:
	docker compose down -v --remove-orphans

smoke:
	python evals/smoke_test.py
