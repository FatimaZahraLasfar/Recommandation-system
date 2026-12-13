# Démonstration, diapositives et notation

Barème sur 20 : démonstration technique 8, qualité du code et du dépôt 6, rapport 4, présentation 2.
Démonstration de 10 minutes puis 5 minutes de questions. **Un pipeline qui ne se relance pas en
séance ne peut pas obtenir tous les points de démonstration**, quel que soit l'état du dépôt.

## Checklist des exigences communes (section 4 des directives)

| Exigence | Où le prouver dans ce dépôt |
|---|---|
| Reproductibilité vérifiable | `make all` depuis un clone ; essai sur une autre machine |
| Git propre | PR relues, historique atomique, `.gitignore`, aucune donnée ni secret |
| Containerisation | `Dockerfile` multi-étapes, non-root, dépendances figées, `.dockerignore` |
| Données versionnées | `dvc.yaml`, `dvc.lock`, configuration du remote documentée, données brutes hors Git |
| Expériences tracées | MLflow : paramètres, métriques, artefacts, commit, MD5 des données |
| Automatisation | `ci.yml` et `cml.yml` avec retour visible dans les PR |
| Tests | `tests/` : unitaires, API, validation de modèle, garde-fou de métriques |
| Documentation | README : architecture, relance, variables, limites |
| Sécurité et licences | pas de secret, données publiques, licence MovieLens citée |

Spécifique à P7 : plusieurs algorithmes, déploiement simultané avec répartition du trafic,
métriques techniques **et** métier, rapports CML de comparaison, workflow de promotion.

## Essai final sur une autre machine (à réaliser avant la livraison)

1. Machine ou VM sans votre environnement, Docker installé.
2. `git clone` du dépôt, rien d'autre.
3. Suivre uniquement le README : `make all`, puis `make demo`.
4. Noter toute étape non documentée, la corriger dans le README, recommencer.
5. Refaire l'essai la veille de la démonstration, avec la connexion de la salle si possible
   (le téléchargement de MovieLens en dépend : prévoir `RECO_OVERRIDES="data.dataset=synthetic"` en secours).

## Script de démonstration individuel (10 minutes)

| Min | Partie | Action |
|---|---|---|
| 0–1 | Présentation | Objectif, schéma d'architecture, ce qui va être relancé |
| 1–3 | Pipeline | Présenter `dvc.yaml`, `dvc.lock`, `params.yaml` et le DAG. Exécuter `dvc repro` après configuration du remote et disponibilité des données. |
| 3–5 | Expérimentation | Interface MLflow : runs comparés, registre, alias `champion`, règle de promotion |
| 5–7 | API | `make all` déjà lancé : `/docs`, un appel `/recommend/1`, bras et modèle servis |
| 7–8 | Test A/B | `make demo` : trafic simulé, `reports/ab_report.md`, CTR, p-value, vainqueur |
| 8–9 | CI et supervision | Une PR avec rapport CML et CI verte ; panneau Prometheus ou `/metrics` |
| 9–10 | Bilan | Limites assumées, retour arrière, conclusion |

Préparer en avance : conteneurs démarrés, données déjà téléchargées si disponibles, onglets ouverts. Lancer
en direct au moins une relance réelle (pipeline ou API). Garder des captures en secours.

## Diapositives (8 à 12), fichier `DEVOPS2026_P7_<NomDuGroupe>_presentation.pptx`

1. Titre, auteur, formation et projet P7
2. Problème et objectif (comparer des recommandeurs, chaîne reproductible)
3. Architecture (schéma obligatoire)
4. Pipeline DVC et reproductibilité
5. Modèles et métriques
6. Suivi MLflow et règle de promotion
7. Service FastAPI et routage A/B
8. Résultat du test A/B (tableau, p-value, interprétation)
9. CI/CD et rapport CML
10. Supervision et alertes
11. Limites et pistes d'amélioration
12. Démonstration en direct (ou conclusion)

## Questions probables (maîtriser l'ensemble du projet)

- Pourquoi le test est-il valide si le trafic est simulé ? Qu'est-ce qui changerait avec du vrai trafic ?
- Que se passe-t-il si un utilisateur est inconnu du modèle ? (repli sur la popularité)
- Comment garantissez-vous qu'un utilisateur reste dans le même bras ? (hachage déterministe, sel)
- Comment fonctionne le découpage train/test et pourquoi évite-t-il la fuite d'information ?
- Que fait `dvc repro` quand seul `svd.n_factors` change ? (relance train et evaluate seulement)
- Comment revenir en arrière après une mauvaise promotion ? (réaffecter l'alias, régénérer `serving.json`)
- Pourquoi le champion n'est-il pas toujours le modèle le plus complexe ? (jeu de données, nombre de facteurs)
- Qu'est-ce qui déclenche le rapport CML et que contient-il ?
- Comment sont gérés les secrets ? (aucun requis ; `.env` ignoré ; CI utilise `GITHUB_TOKEN`)
- Quelles alertes avez-vous définies et pourquoi ces seuils ?
- Qu'est-ce qu'une p-value non significative vous apprend ? (pas de preuve d'écart, pas preuve d'égalité)
