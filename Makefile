.PHONY: up migrate seed test
up:
	docker compose up -d --build --wait
migrate:
	docker compose exec -T api uv run --locked alembic upgrade head
seed:
	docker compose exec -T api uv run --locked python -m scripts.seed
test:
	docker compose exec -T api uv run --locked pytest -q
