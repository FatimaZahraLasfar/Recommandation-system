"""Chargement des paramètres, suivi MLflow et utilitaires de traçabilité."""
import hashlib
import os
import subprocess
from pathlib import Path

import yaml


def load_params(path=None):
    """Lit params.yaml. RECO_OVERRIDES="svd.n_factors=100,eval.k=5" surcharge des clés."""
    path = Path(path or os.environ.get("RECO_PARAMS", "params.yaml"))
    params = yaml.safe_load(path.read_text(encoding="utf-8"))
    for item in filter(None, os.environ.get("RECO_OVERRIDES", "").split(",")):
        key, value = item.split("=", 1)
        parts = key.strip().split(".")
        node = params
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = yaml.safe_load(value)
    return params


def setup_mlflow(params):
    import mlflow

    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment(params["mlflow"]["experiment"])
    return mlflow


def git_commit():
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL, text=True
        )
        return out.strip()
    except Exception:
        return os.environ.get("GITHUB_SHA", "unknown")[:7]


def file_md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
