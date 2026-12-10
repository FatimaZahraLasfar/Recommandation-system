# Organisation du travail : responsabilités, Git et ordre des tâches

Le barème évalue le dépôt (6 pts) et la démonstration (8 pts). En travail individuel, utilisez la répartition ci-dessous comme découpage fonctionnel et conservez un historique Git clair et vérifiable.

## Répartition

| | Personne A — modèles et expériences | Personne B — service et automatisation |
|---|---|---|
| Code | `data.py`, `models.py`, `metrics.py`, `train.py`, `evaluate.py`, `promote.py` | `api.py`, `ab.py`, `simulate.py`, `config.py` |
| Infra | `dvc.yaml`, remote DVC, MLflow | `Dockerfile`, `docker-compose.yml`, workflows CI et CML |
| Tests | tests de modèles et de données | tests API, A/B, garde-fou de métriques |
| Rapport | pipeline, reproductibilité, expérimentation | architecture, automatisation, supervision, A/B |

Chaque contributeur présente sa partie, mais doit comprendre l'ensemble du projet. Dans un travail individuel, utilisez cette répartition comme découpage fonctionnel et relisez vos changements avant chaque fusion.

## Contrat technique entre les composants

- Interface des modèles : `fit(train, items)` et `recommend(user_id, k) -> list[int]`.
- Registre MLflow : modèle `recommender`, tag `algo`, alias `champion`.
- Fichiers échangés : `models/<algo>.joblib`, `serving/serving.json`, `metrics/metrics.json`.

## Règles Git

- `main` : branche stable. `develop` : branche d'intégration. Les branches `feature/`, `fix/` et `docs/` sont fusionnées dans `develop` après vérification. En travail individuel, vérifiez et testez vos changements avant chaque fusion.
- Une branche par tâche : `feature/…`, `fix/…`, `docs/…`, `ci/…`.
- Commits atomiques, au présent ou à l'impératif, explicites : `feat: ajoute le modèle hybride`,
  `fix: exclut les items déjà vus`, `ci: ajoute la matrice CML`.
- Fusion par *squash* ou *merge* au choix, mais un historique lisible.
- Avant le premier `git add` : vérifier `.gitignore`. Un fichier volumineux ou un secret dans
  l'historique est pénalisé et difficile à retirer (`git rm --cached` ne suffit pas).
- Ne jamais commiter `data/`, `models/`, `mlflow.db`, `.env`.
- Activer dans GitHub : Settings → Branches → règle sur `main` (PR requise, 1 approbation, CI verte).

## Ordre conseillé

1. **Socle (les deux)** : dépôt, README, `.gitignore`, contrat d'interface, branche protégée, CI minimale.
2. **Squelette de bout en bout** : A fait tourner `dvc repro` sur des données synthétiques ;
   B fait répondre l'API avec le modèle de popularité dans Docker. Même naïf, tout doit tourner.
3. **Vraies données et trois modèles** : A bascule sur ml-100k, ajuste les hyperparamètres ;
   B ajoute journal A/B, `/feedback`, `/ab/summary`.
4. **Automatisation** : B finalise CI et CML ; A configure le remote DVC et la règle de promotion.
5. **Supervision et A/B complet** : B ajoute Prometheus et alertes, lance la simulation ;
   A produit la comparaison finale des expériences.
6. **Verrouillage** : tests complets, README exact, essai depuis un clone propre sur **une autre machine**,
   création de `baseline/metrics.json`, gel du code.
7. **Livrables** : rapport PDF, 8 à 12 diapositives, répétition de la démonstration chronométrée.

Définition de « terminé » pour une tâche : code relu et fusionné, test associé, README à jour si
une commande ou une variable change, CI verte.

## Écrire le rapport au fil de l'eau

Dès qu'un composant fonctionne, rédigez sa section pendant que les détails sont frais (voir
`RAPPORT_PLAN.md`). Capturez les figures tout de suite : tableau MLflow, rapport CML dans une PR,
résultat de `/ab/summary`, sortie de `dvc dag`, panneau Prometheus.
