"""Évalue les modèles entraînés, journalise les métriques dans MLflow, produit figure et JSON."""
import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import load_params, setup_mlflow  # noqa: E402
from .metrics import evaluate  # noqa: E402


def main():
    params = load_params()
    mlflow = setup_mlflow(params)
    client = mlflow.tracking.MlflowClient()
    test = pd.read_csv("data/processed/test.csv")
    runs = json.loads(Path("models/runs.json").read_text())
    k = params["eval"]["k"]

    results = {}
    for algo in params["models"]:
        model = joblib.load(f"models/{algo}.joblib")
        results[algo] = evaluate(model, test, k)
        for key, value in results[algo].items():
            client.log_metric(runs[algo]["run_id"], key, float(value))
        print(algo, {m: round(v, 4) for m, v in results[algo].items()})

    Path("metrics").mkdir(exist_ok=True)
    Path("metrics/metrics.json").write_text(json.dumps(results, indent=2))

    Path("figures").mkdir(exist_ok=True)
    algos, keys = list(results), ["hit_rate_at_k", "recall_at_k", "ndcg_at_k"]
    x, w = np.arange(len(algos)), 0.25
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, key in enumerate(keys):
        ax.bar(x + i * w, [results[a][key] for a in algos], w, label=key)
    ax.set_xticks(x + w, algos)
    ax.set_title(f"Comparaison hors ligne (k={k})")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/metrics.png", dpi=120)


if __name__ == "__main__":
    main()
