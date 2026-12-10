"""Entraîne les modèles, les trace dans MLflow et les enregistre dans le registre."""
import json
import os
from pathlib import Path

import joblib
import pandas as pd

from .config import file_md5, git_commit, load_params, setup_mlflow
from .models import build_model


def main():
    params = load_params()
    mlflow = setup_mlflow(params)
    client = mlflow.tracking.MlflowClient()
    reg = params["mlflow"]["registered_model"]

    train = pd.read_csv("data/processed/train.csv")
    items = pd.read_csv("data/processed/items.csv")
    data_md5 = file_md5("data/processed/train.csv")
    Path("models").mkdir(exist_ok=True)

    runs = {}
    for algo in params["models"]:
        model = build_model(algo, params).fit(train, items)
        path = Path("models") / f"{algo}.joblib"
        joblib.dump(model, path)
        with mlflow.start_run(run_name=algo) as run:
            mlflow.log_params(
                {
                    "algo": algo,
                    "k": params["eval"]["k"],
                    "dataset": params["data"]["dataset"],
                    "n_train": len(train),
                    **{f"{algo}.{k}": v for k, v in params.get(algo, {}).items()},
                }
            )
            mlflow.set_tags({"git_commit": git_commit(), "data_md5": data_md5,
                             "ci": os.environ.get("GITHUB_ACTIONS", "false")})
            mlflow.log_artifact(str(path), artifact_path="model")
            mv = mlflow.register_model(f"runs:/{run.info.run_id}/model", reg)
        client.set_model_version_tag(reg, mv.version, "algo", algo)
        runs[algo] = {"run_id": run.info.run_id, "version": mv.version}
        print(f"{algo}: run {run.info.run_id[:8]} -> {reg} v{mv.version}")

    Path("models/runs.json").write_text(json.dumps(runs, indent=2))


if __name__ == "__main__":
    main()
