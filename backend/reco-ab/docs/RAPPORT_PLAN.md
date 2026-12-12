# Plan du rapport technique (10 à 15 pages hors annexes)

Le rapport décrit **une chaîne**, pas seulement un modèle. Nom du fichier :
`DEVOPS2026_P7_<NomDuGroupe>_rapport.pdf`. Poids du rapport : 4 points sur 20.

| Section | Pages | Contenu à y mettre | Preuves / figures |
|---|---|---|---|
| Contexte et objectifs | 1 | Plateforme e-commerce, comparer des moteurs en conditions quasi réelles ; périmètre (ml-100k, 3 modèles + baseline) ; contraintes assumées : pas de vrai trafic, travail individuel, durée | — |
| Architecture | 1,5 | Schéma d'ensemble (celui du README), flux de données, composants, outils, environnements (local, Docker, CI) | Schéma d'architecture, tableau outils/rôles |
| Pipeline et reproductibilité | 2 | Étapes DVC, `params.yaml`, remote, `dvc.lock`, commande de relance, Docker, dépendances figées, test sur une autre machine | Sortie de `dvc dag`, extrait `dvc.yaml`, capture du remote |
| Expérimentation | 2,5 | Modèles et paramètres, métriques (hit, NDCG, couverture), comparaison des runs MLflow, balayage de `n_factors`, règle de promotion et décision prise | Tableau de comparaison, capture MLflow, rapport CML, figure `metrics.png` |
| Test A/B | 2 | Principe du routage par hachage, journal, métriques techniques et métier, test z, résultat et interprétation, validité du protocole | Résultat de `/ab/summary`, `ab_report.md`, formule du test |
| Automatisation et déploiement | 2 | Workflows CI et CML, tests (unitaires, API, validation de modèle), Docker Compose, stratégie de déploiement et de retour arrière (changer l'alias `champion` / `serving.json`) | Capture d'une PR avec rapport CML, CI verte |
| Supervision | 1 | Métriques exposées, seuils d'alerte, sondes de santé, ce qu'on surveillerait en production (dérive, CTR par bras) | Capture Prometheus, extrait `alerts.yml` |
| Bilan | 1,5 | Choix justifiés, difficultés réelles, limites, pistes (vrai trafic, bandits, feature store, version figée du registre) | — |

## Éléments qui font la différence

- **Justifier chaque choix** : pourquoi TruncatedSVD plutôt qu'un modèle plus lourd, pourquoi un
  hachage déterministe, pourquoi un découpage temporel (évite la fuite d'information).
- **Assumer les limites** : le trafic est simulé par rejeu. Dites-le dans le contexte, dans la
  section A/B et dans le bilan. Une limite explicite est mieux notée qu'une limite cachée.
- **Montrer un résultat honnête** : si le challenger ne bat pas le champion, ou si la différence
  n'est pas significative, c'est un résultat valide. Expliquez-le (taille d'échantillon, p-value).
- **Citer des chiffres tirés de vos exécutions**, avec le commit et le run MLflow correspondants.
- Citer MovieLens (Harper & Konstan, 2015) et indiquer sa licence.

## À ne pas oublier

- Le tableau de supervision doit nommer les **seuils** et leur justification.
- Parler du retour arrière même si vous ne l'automatisez pas : décrire la procédure.
- Annexes : arborescence du dépôt, `params.yaml`, extraits des workflows, journal des commandes de relance.
