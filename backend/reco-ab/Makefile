.PHONY: install pipeline test lint api simulate all demo baseline

install:
	pip install -r requirements-dev.txt

pipeline:
	dvc repro
	python -m reco.promote

test:
	pytest -q

lint:
	ruff check src tests scripts

api:
	uvicorn reco.api:app --reload --port 8000

simulate:
	python -m reco.simulate --url http://localhost:8000 --n-users 500

baseline:
	mkdir -p baseline && cp metrics/metrics.json baseline/metrics.json

# Une seule commande : MLflow + pipeline + API dans Docker
all:
	docker compose up --build -d mlflow
	docker compose run --rm pipeline
	docker compose up -d api

# Rejoue du trafic simulé contre l'API conteneurisée et écrit reports/ab_report.md
demo:
	docker compose up -d --wait api
	docker compose run --rm pipeline python -m reco.simulate --url http://api:8000 --n-users 500
