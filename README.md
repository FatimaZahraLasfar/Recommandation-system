# Recommendation System with DevOps & MLOps
 
[![CI](https://github.com/FatimaZahraLasfar/Recommandation-system/actions/workflows/ci.yml/badge.svg)](https://github.com/FatimaZahraLasfar/Recommandation-system/actions/workflows/ci.yml)
[![CML experiments](https://github.com/FatimaZahraLasfar/Recommandation-system/actions/workflows/cml.yml/badge.svg)](https://github.com/FatimaZahraLasfar/Recommandation-system/actions/workflows/cml.yml)
 
Project **P7 — Product recommendation with A/B testing**, DevOps & MLOps module,
Master SDIA, ENSET Mohammedia (Hassan II University), academic year 2026–2027.
 
A movie recommendation system built on **MovieLens 100K**. Four recommenders
(popularity, SVD collaborative filtering, content-based, hybrid) are trained in a
reproducible pipeline, tracked and registered, served behind a FastAPI service that splits
users between a **champion** and a **challenger** model, and observed with Prometheus.
A React web app ("Vero Movies") consumes the API and shows the A/B dashboard.
 
> The goal of the module is not the best model. It is a reproducible, versioned,
> containerised and automated chain that a third party can re-run on their own.
 
## Contents
 
- [Features](#features)
- [Architecture](#architecture)
- [Offline results](#offline-results)
- [Quick start](#quick-start)
- [Frontend](#frontend)
- [API](#api)
- [DVC remote (Backblaze B2)](#dvc-remote-backblaze-b2)
- [CI/CD](#cicd)
- [Monitoring](#monitoring)
- [A/B testing: what the data can and cannot show](#ab-testing-what-the-data-can-and-cannot-show)
- [Known limitations](#known-limitations)
- [Repository structure](#repository-structure)
- [Documentation](#documentation)
- [Team](#team)
 
## Features
 
| Area | What is implemented | Tool |
|---|---|---|
| Models | Popularity, `TruncatedSVD` (collaborative), genre-based content similarity, weighted hybrid (0.7 SVD / 0.3 content) | scikit-learn |
| Data and pipeline | Stages `download → prepare → train → evaluate`, `dvc.lock`, Backblaze B2 remote | DVC |
| Experiments | Params, metrics, tags (`data_md5`, `git_commit`, `ci`), model registry with a promotion rule | MLflow |
| Serving | `/recommend`, `/feedback`, `/ab/summary`, `/config`, `/health`, `/ready`, `/metrics/` | FastAPI |
| A/B test | Deterministic hash-based assignment, impressions, clicks, CTR, two-proportion z-test | `reco.ab` |
| Automation | Lint + tests + Docker smoke test; CML matrix over `svd.n_factors` ∈ {10, 20, 50} with a report posted in the PR | GitHub Actions, CML |
| Containers | Multi-stage image, non-root user, health checks, Compose stack | Docker |
| Monitoring | `reco_requests_total`, `reco_clicks_total`, `reco_latency_seconds`, three alert rules | Prometheus |
| Web app | Discover, catalogue, watchlist, profile, A/B analytics dashboard | React, Vite, TypeScript |
 
## Architecture
 
```mermaid
flowchart LR
  subgraph Data
    G[GroupLens ml-100k] -->|download| R[data/raw]
    R -->|prepare| P[data/processed]
  end
  subgraph "DVC pipeline"
    P -->|train| M[models/*.joblib]
    M -->|evaluate| X[metrics.json]
  end
  P -.-> ML[(MLflow runs + registry)]
  M -.-> ML
  X -->|promote| S[serving/serving.json]
  S --> API
  M --> API[FastAPI<br/>A/B routing by hash]
  UI[React app :3000] -->|HTTP / JSON| API
  API -->|impressions + clicks| L[logs/ab_events.jsonl]
  L -->|/ab/summary| T[z-test]
  API -->|/metrics/| PR[Prometheus :9090]
  GH[GitHub Actions] -->|CI| API
  GH -->|CML matrix report| PRC[Pull request comment]
  R -. dvc push/pull .-> B2[(Backblaze B2)]
```
 
The pipeline, MLflow and the API share one Docker image (`reco-ab:latest`). The frontend runs
separately (Vite dev server); it is not part of the Compose stack.
 
## Offline results
 
Evaluation: leave-last-3-positives-out per user (positive = rating ≥ 4), `k = 10`, seed 42,
920 test users, a single run per configuration.
Reference configuration (`svd.n_factors = 20`, from `backend/reco-ab/metrics/metrics.json`):
 
| Model | Hit@10 | NDCG@10 | Coverage |
|---|---:|---:|---:|
| Popularity | 0.241 | 0.066 | 0.058 |
| SVD | **0.417** | **0.128** | 0.238 |
| Content | 0.074 | 0.020 | 0.292 |
| Hybrid | 0.370 | 0.115 | 0.260 |
 
On MovieLens 100K, SVD is the most relevant model for `n_factors` = 10, 20 and 50, and the
hybrid model with its untuned weights does not beat it. Coverage grows with `n_factors`
without a systematic gain in relevance. The CML workflow posts the full comparison in each
pull request. On the synthetic dataset used by the tests, the ranking differs (the hybrid is
best at 10 factors), so conclusions depend on the data. These results come from one seed and
one split; do not read small gaps as differences.
 
## Quick start
 
### With Docker (recommended)
 
Requirements: Docker with Compose, and Internet access to download MovieLens 100K.
 
```bash
git clone https://github.com/FatimaZahraLasfar/Recommandation-system
cd Recommandation-system/backend/reco-ab
make all        # MLflow + full pipeline + API
make demo       # simulated traffic -> reports/ab_report.md
```
 
| Service | URL |
|---|---|
| API (Swagger UI) | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Prometheus (optional) | http://localhost:9090 |
 
Start Prometheus with `docker compose --profile monitoring up -d prometheus`.
 
Without `make`:
 
```bash
docker compose up --build -d mlflow
docker compose run --rm pipeline
docker compose up -d api
```
 
### Local development (no Docker)
 
```bash
cd backend/reco-ab
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
make pipeline   # dvc repro + promotion
make test       # unit, API and model-validation tests
make api        # API on http://localhost:8000
```
 
For a quick offline check: `RECO_OVERRIDES="data.dataset=synthetic" make pipeline`.
 
## Frontend
 
```bash
cd frontend
cp .env.example .env     # set VITE_API_BASE_URL if the API is not on 127.0.0.1:8000
npm ci
npm run dev              # http://localhost:3000
```
 
Other scripts: `npm run lint` (type check with `tsc --noEmit`) and `npm run build`.
`VITE_TMDB_API_KEY` is optional (live movie metadata). Without it the app uses the local
catalogue of 39 films; other films are shown without a poster.
The user selector takes a MovieLens user ID (1–943). It is not an authenticated account.
 
## API
 
| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness probe |
| GET | `/ready` | Models loaded, algorithm of each arm |
| GET | `/config` | Current serving configuration (`serving.json`) |
| GET | `/recommend/{user_id}?k=10` | Recommendations (`k` between 1 and 50) with `request_id`, `arm`, `algo`, `fallback` |
| POST | `/feedback` | Records a click: `{user_id, item_id, request_id}` (HTTP 202) |
| GET | `/ab/summary` | Impressions, clicks, CTR per arm, z-test, winner if significant |
| GET | `/metrics/` | Prometheus exposition |
 
```bash
curl "http://localhost:8000/recommend/42?k=5"
curl -X POST http://localhost:8000/feedback -H "Content-Type: application/json" \
     -d '{"user_id": 42, "item_id": 50, "request_id": "<request_id from /recommend>"}'
curl http://localhost:8000/ab/summary
```
 
Users are assigned to an arm by `md5(salt:user_id)`; the same user always gets the same arm
while `ab.salt` is unchanged. Unknown users fall back to the popularity model.
 
## DVC remote (Backblaze B2)
 
The remote `backblaze` (bucket `reco-ab-dvc-storage`, endpoint
`https://s3.eu-central-003.backblazeb2.com`) is declared in `backend/reco-ab/.dvc/config`.
Credentials are **not** in the repository:
 
```bash
cd backend/reco-ab
dvc remote modify --local backblaze access_key_id YOUR_KEY_ID
dvc remote modify --local backblaze secret_access_key YOUR_SECRET
dvc pull
```
 
They are stored in `.dvc/config.local`, which Git ignores. Use an application key that can
list, read and write the bucket, with no restrictive `namePrefix` (DVC uses `files/md5/`).
 
## CI/CD
 
| Workflow | Trigger | Jobs |
|---|---|---|
| `ci.yml` | push, pull request | `backend` (Ruff, pytest), `frontend` (npm ci, type check, build), `docker` (image build + pipeline smoke test on synthetic data) |
| `cml.yml` | pull request, push on `feature/backend-structure` | `experiments` matrix over `n_factors` (`dvc exp run`, metric checks), `report` (comparison report and chart, PR comment via CML) |
 
The test suite has 32 tests, including model-validation tests (a quality threshold and
"trained models beat the popularity baseline"). Pull requests follow
`.github/PULL_REQUEST_TEMPLATE.md`.
 
Branches: `main` (stable), `develop` (integration), `feature/*` merged by pull request.
 
## Monitoring
 
Prometheus scrapes `api:8000/metrics/` every 10 s. Custom metrics: `reco_requests_total`
(`arm`, `algo`), `reco_clicks_total` (`arm`), `reco_latency_seconds` (histogram, `arm`).
`monitoring/alerts.yml` defines `RecoHighLatencyP95` (> 0.2 s), `RecoApiDown` and
`RecoChallengerCtrDrop`. Example queries: `rate(reco_requests_total[5m])` and
`reco_latency_seconds_sum`. There is no Alertmanager and no Grafana in this repository.
 
Prometheus counters live in the API process and reset when the container restarts, while
the A/B journal (`logs/ab_events.jsonl`) is persisted in a volume. The two sources can
therefore disagree.
 
## A/B testing: what the data can and cannot show
 
The mechanism works end to end: deterministic assignment, logging, CTR, z-test, dashboard.
The numbers collected during manual use are **not** evidence that one model is better:
the control arm had only a handful of impressions, and `/feedback` does not check that a
`request_id` matches an issued impression. For a meaningful result, run `make demo`
(simulated users) or real traffic, fix the sample size in advance, and use an exact test
when counts are small.
 
## Known limitations
 
- Single seed and split, hybrid weights not tuned, content model uses genres only.
- No diversity metric, no data-drift detection.
- Frontend is not containerised; no automated deployment or image registry.
- MLflow runs on local SQLite; the `git_commit` tag is `unknown` inside the container.
- Rollback is manual (edit `serving/serving.json` or the registry alias).
- Click feedback is not validated against issued impressions.
 
## Repository structure
 
```text
Recommandation-system/
├── .github/
│   ├── workflows/ci.yml, cml.yml
│   └── PULL_REQUEST_TEMPLATE.md
├── backend/reco-ab/
│   ├── src/reco/        data, models, metrics, train, evaluate, promote, ab, api, simulate
│   ├── tests/           32 tests
│   ├── scripts/         run_pipeline.sh, build_report.py
│   ├── monitoring/      prometheus.yml, alerts.yml
│   ├── baseline/        reference metrics used by CML
│   ├── docs/
│   ├── dvc.yaml, dvc.lock, params.yaml
│   ├── Dockerfile, docker-compose.yml, Makefile
│   └── requirements*.txt
├── frontend/            React 19 + Vite + TypeScript + Tailwind
└── README.md
```
 
## Documentation
 
- [Backend guide](backend/reco-ab/README.md)
- [Demo and grading guide](backend/reco-ab/docs/DEMO_ET_NOTATION.md)
- [Report plan](backend/reco-ab/docs/RAPPORT_PLAN.md)
- [Teamwork and responsibilities](backend/reco-ab/docs/TRAVAIL_A_DEUX.md)
 
## Team
 
- Fatima Zahra Lasfar
- Soukaina Ait Ali
 
Supervisor of the module: Pr. Soufiane Hamida.
 
## Data and licence
 
The dataset is [MovieLens 100K](https://grouplens.org/datasets/movielens/100k/) from GroupLens
Research. It is downloaded at run time and not committed; follow the GroupLens terms of use.
No licence file is currently present in the repository; add one if the project is published.
 
