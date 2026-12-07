.PHONY: install migrate seed test samples run lint-offline

install:
	python -m pip install -r requirements-dev.txt

migrate:
	python -m alembic upgrade head

seed:
	python scripts/seed_db.py

test:
	python -m pytest tests/ -v

samples:
	python scripts/render_samples.py --draft

run:
	uvicorn app.main:get_app --factory --port 8000
