# Recommendation System — DevOps & MLOps

An end-to-end recommendation system developed as part of the DevOps & MLOps module at ENSET Mohammedia (2026–2027).

The project combines recommendation algorithms, A/B testing, experiment tracking, data versioning, containerization, CI/CD, and a web interface.

## Repository Structure

```text
Recommandation-system/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── cml.yml
├── backend/
│   └── reco-ab/
│       ├── src/
│       ├── tests/
│       ├── scripts/
│       ├── docs/
│       ├── monitoring/
│       ├── dvc.yaml
│       ├── params.yaml
│       ├── Dockerfile
│       ├── docker-compose.yml
│       ├── Makefile
│       └── README.md
├── frontend/
│   ├── src/
│   ├── package.json
│   └── package-lock.json
└── README.md
```

## Project Components

### Backend
- Popularity-based recommendation.
- Collaborative filtering using SVD.
- Content-based recommendation.
- Hybrid recommendation.
- A/B testing and traffic allocation.
- FastAPI REST API.
- MLflow experiment tracking and model registry.
- DVC data and pipeline versioning.

### Frontend
Web interface for interacting with the recommendation system.

### DevOps & MLOps
- Docker and Docker Compose.
- GitHub Actions continuous integration.
- CML experiment comparison reports.
- DVC remote storage using Backblaze B2.
- Prometheus monitoring.

## Development Workflow

The repository uses the following branches:

- `main`: stable project version.
- `develop`: integration branch.
- `feature/backend-structure`: backend development.
- `feature/frontend`: frontend development.

Feature branches are integrated into `develop` through pull requests. The final integration into `main` is performed through a reviewed pull request.

## Documentation

- [Backend documentation](backend/reco-ab/README.md)
- [Demonstration and grading guide](backend/reco-ab/docs/DEMO_ET_NOTATION.md)
- [Technical report plan](backend/reco-ab/docs/RAPPORT_PLAN.md)
- [Teamwork and responsibilities](backend/reco-ab/docs/TRAVAIL_A_DEUX.md)

## Team

- Fatima Zahra Lasfar
- Soukaina AIT ALI

Academic project — DevOps & MLOps, ENSET Mohammedia, 2026–2027.
