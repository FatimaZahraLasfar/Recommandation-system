"""Règle de promotion : le meilleur modèle devient 'champion' dans le registre MLflow
s'il bat le champion actuel d'au moins `promotion.min_improvement` sur la métrique choisie.
Écrit aussi serving/serving.json (configuration lue par l'API : champion vs challenger)."""
import json
from pathlib import Path

from .config import load_params, setup_mlflow


def main():
    params = load_params()
    mlflow = setup_mlflow(params)
    client = mlflow.tracking.MlflowClient()
    reg = params["mlflow"]["registered_model"]
    metric = params["promotion"]["metric"]
    margin = params["promotion"]["min_improvement"]

    metrics = json.loads(Path("metrics/metrics.json").read_text())
    runs = json.loads(Path("models/runs.json").read_text())
    ranking = sorted(metrics, key=lambda a: metrics[a][metric], reverse=True)
    best = ranking[0]

    champ_algo = champ_score = None
    try:
        champ = client.get_model_version_by_alias(reg, "champion")
        champ_algo = champ.tags.get("algo")
        champ_score = client.get_run(champ.run_id).data.metrics.get(metric)
    except Exception:
        pass  # pas encore de champion

    if champ_algo is None or champ_score is None or metrics[best][metric] > champ_score + margin:
        client.set_registered_model_alias(reg, "champion", runs[best]["version"])
        decision, champion = "promu", best
    else:
        decision, champion = "champion conservé", champ_algo
    challenger = next((a for a in ranking if a != champion), champion)

    serving = {
        "champion": champion,
        "challenger": challenger,
        "challenger_share": params["ab"]["challenger_share"],
        "salt": params["ab"]["salt"],
        "decision": decision,
        "metric": metric,
        "candidate": best,
        "candidate_score": metrics[best][metric],
        "previous_champion": champ_algo,
        "previous_score": champ_score,
        "min_improvement": margin,
    }
    Path("serving").mkdir(exist_ok=True)
    Path("serving/serving.json").write_text(json.dumps(serving, indent=2))
    print(json.dumps(serving, indent=2))


if __name__ == "__main__":
    main()
