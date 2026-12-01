# P7 — Recommandation de produits avec test A/B

Projet de fin de module DevOps et MLOps (2026-2027). Trois moteurs de recommandation
(filtrage collaboratif, fondé sur le contenu, hybride) sont entraînés, tracés, versionnés,
déployés derrière une API qui répartit le trafic entre un modèle **champion** et un
**challenger**, puis comparés par un test statistique sur des clics simulés.

> L'objectif n'est pas le meilleur modèle : c'est une chaîne reproductible, versionnée,
> containerisée et automatisée qu'un tiers peut relancer seul.

## Architecture

```mermaid
flowchart LR
  subgraph Données
    G[GroupLens ml-100k] -->|download| R[data/raw]
    R -->|prepare| P[data/processed<br/>train / test / items]
  end
  subgraph "Pipeline DVC"
    P -->|train| M[models/*.joblib]
    M -->|evaluate| X[metrics.json + figure]
  end
  P -.-> ML[(MLflow<br/>runs + registre)]
  M -.-> ML
  X -.-> ML
  X -->|promote| S[serving/serving.json<br/>alias champion]
  S --> API
  M --> API[API FastAPI<br/>routage A/B par hachage]
  API -->|impressions + clics| L[logs/ab_events.jsonl]
  L -->|/ab/summary| T[test z de deux proportions]
  API -->|/metrics| PR[Prometheus]
  GH[GitHub Actions] -->|CI : lint + tests + image| API
  GH -->|CML : matrice d'expériences| PRC[Rapport dans la PR]
```

| Composant | Rôle | Outil |
|---|---|---|
| Code, revues | branches, pull requests | Git / GitHub |
| Données et artefacts | pipeline `dvc.yaml`, remote | DVC |
| Expériences et modèles | runs, métriques, registre, alias `champion` | MLflow |
| Service | `/recommend`, `/feedback`, `/ab/summary`, `/metrics` | FastAPI |
| Environnement | image multi-étapes, Compose | Docker |
| Intégration continue | lint, tests, rapport comparatif dans les PR | GitHub Actions + CML |
| Supervision | latence, trafic par bras, clics, alertes | Prometheus |

## Démarrage rapide (une commande, Docker)

Prérequis : Docker et Docker Compose, accès Internet (téléchargement de MovieLens 100K).

```bash
git clone <URL_DU_DEPOT> && cd reco-ab
make all          # MLflow + pipeline complet + API
make demo         # trafic simulé -> reports/ab_report.md
```

- API : http://localhost:8000/docs · MLflow : http://localhost:5000
- Résultat du test A/B : `reports/ab_report.md`
- Supervision (optionnel) : `docker compose --profile monitoring up -d prometheus` puis http://localhost:9090

Sans `make` : `docker compose up --build -d mlflow && docker compose run --rm pipeline && docker compose up -d api`.

## Installation locale (développement)

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
dvc remote list            # le remote est déjà configuré dans .dvc/config (voir ci-dessous)
dvc pull                   # récupère données et modèles versionnés (ou : dvc repro)
make pipeline              # dvc repro + promotion
make test                  # tests unitaires, API, validation de modèle
make api                   # API sur http://localhost:8000
make simulate              # trafic simulé contre l'API locale
```

Pour un essai rapide sans Internet : `RECO_OVERRIDES="data.dataset=synthetic" make pipeline`.

### Mise en place initiale de DVC (une seule fois, par un des deux membres)

```bash
git init && dvc init
dvc remote add -d storage <CHEMIN_OU_URL>     # dossier partagé, S3, Google Drive, DagsHub...
dvc repro && dvc push
git add . && git commit -m "feat: pipeline DVC initial"
```

Les données brutes et les modèles ne sont jamais commités dans Git : seuls `dvc.yaml`, `dvc.lock`,
`params.yaml` et `metrics/metrics.json` le sont.

## Variables d'environnement

| Variable | Défaut | Rôle |
|---|---|---|
| `MLFLOW_TRACKING_URI` | `sqlite:///mlflow.db` | serveur ou base MLflow |
| `USE_REGISTRY` | `0` | l'API charge les modèles depuis le registre (repli sur `models/`) |
| `REGISTERED_MODEL` | `recommender` | nom du modèle enregistré |
| `MODELS_DIR` | `models` | dossier des `.joblib` |
| `SERVING_CONFIG` | `serving/serving.json` | champion, challenger, part de trafic |
| `AB_LOG` | `logs/ab_events.jsonl` | journal des impressions et clics |
| `RECO_OVERRIDES` | vide | surcharge de `params.yaml`, ex. `svd.n_factors=50,eval.k=5` |

Aucun secret n'est nécessaire. Copier `.env.example` en `.env` si besoin (fichier ignoré par Git).

## Pipeline et modèles

`dvc repro` exécute quatre étapes : `download` → `prepare` → `train` → `evaluate`.

- **Découpage** : temporel par utilisateur ; les 3 derniers items positifs (note ≥ 4) forment le test.
- **popularity** : baseline naïf. **svd** : factorisation tronquée de la matrice des positifs.
  **content** : similarité cosinus sur les genres. **hybrid** : somme pondérée des scores normalisés.
- **Métriques** (top-k, k=10) : hit rate, précision, rappel, NDCG, couverture du catalogue.
- Chaque exécution est tracée dans MLflow avec paramètres, métriques, artefact, commit Git
  et empreinte MD5 des données ; chaque modèle est enregistré dans le registre.

### Règle de promotion

Le modèle au meilleur `hit_rate_at_k` devient `champion` dans le registre MLflow s'il dépasse le
champion actuel d'au moins `promotion.min_improvement` (0,005 par défaut, dans `params.yaml`).
Sinon le champion est conservé. `python -m reco.promote` écrit `serving/serving.json` : le champion
est le bras `control`, le meilleur autre modèle est le `challenger`.

## Test A/B

- **Affectation** : `md5(sel:user_id)` ramené à [0, 1] ; l'utilisateur reste dans le même bras.
- **Journal** : chaque recommandation (`impression`) et chaque `POST /feedback` (`click`) est écrit
  dans `logs/ab_events.jsonl`.
- **Analyse** : `GET /ab/summary` donne CTR par bras, statistique z, p-value et vainqueur (α = 0,05).
- **Trafic simulé** : `reco.simulate` rejoue les positifs mis de côté ; un utilisateur « clique »
  si un item recommandé figure dans ses positifs du test.

## Intégration continue

- `.github/workflows/ci.yml` : lint (ruff), tests (pytest), construction de l'image Docker et
  exécution du pipeline dans l'image.
- `.github/workflows/cml.yml` : sur chaque pull request, matrice `svd.n_factors ∈ {10, 20, 50}`,
  pipeline complet pour chaque valeur, garde-fou qualité, puis commentaire CML avec tableaux,
  écart à la popularité, écart à la référence `baseline/metrics.json` et courbe comparative.
  Créer la référence après un premier pipeline validé : `make baseline`, puis commit.

## Supervision

`/metrics` expose `reco_requests_total{arm,algo}`, `reco_clicks_total{arm}` et
`reco_latency_seconds{arm}`. `monitoring/alerts.yml` définit trois alertes : latence p95 > 200 ms,
API injoignable, CTR du challenger inférieur de moitié à celui du contrôle.
`/health` et `/ready` servent de sondes de santé (utilisées par Docker).

## Tests

`make test` : génération et découpage des données (absence de fuite), format des sorties des
modèles (k éléments, sans doublon, sans item déjà vu, repli utilisateur inconnu, déterminisme),
test de validation de modèle (seuils de performance), affectation A/B et test z, API complète.
`tests/test_pipeline_metrics.py` contrôle les métriques réelles après le pipeline (exécuté en CI).

## Sécurité et licences

- Aucun secret dans le dépôt ni dans l'image ; l'image tourne en utilisateur non-root.
- MovieLens (GroupLens) : usage de recherche et d'enseignement non commercial, citation requise
  (Harper & Konstan, 2015, *ACM TiiS*). Données publiques anonymisées.
- Images de base : `python:3.11-slim`, `prom/prometheus`.

## Limites connues

- Pas de vrai trafic : le test A/B est un rejeu sur données conservées. La CTR simulée mesure
  l'accord avec des préférences passées, pas un comportement réel, et chaque utilisateur n'est
  exposé qu'une fois.
- Le contenu se limite aux genres ; démarrage à froid traité par repli sur la popularité.
- La comparaison au champion suppose le même jeu de données entre deux exécutions.
- L'API charge la dernière version de l'algorithme choisi, pas une version figée du registre.
- Les chiffres du jeu synthétique (tests, CI) ne remplacent pas ceux de MovieLens.

## Structure du dépôt

```
src/reco/         data, models, metrics, train, evaluate, promote, ab, api, simulate, config
tests/            unitaires, API, validation de modèle, garde-fou de métriques
scripts/          run_pipeline.sh, build_report.py (rapport CML)
monitoring/       prometheus.yml, alerts.yml
.github/          workflows CI et CML, modèle de pull request
docs/             travail à deux, plan du rapport, démonstration et notation
dvc.yaml  params.yaml  Dockerfile  docker-compose.yml  Makefile
```
