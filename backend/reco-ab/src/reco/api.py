
"""API de recommandation FastAPI avec routage A/B, journal d'événements et métriques Prometheus."""

import json
import os
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
from fastapi import FastAPI, Query
from fastapi import Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, make_asgi_app
from pydantic import BaseModel, Field

from .ab import assign_arm, summarize

DEFAULT_SERVING = {
    "champion": "hybrid",
    "challenger": "svd",
    "challenger_share": 0.5,
    "salt": "ab-v1",
}

REQUESTS = Counter(
    "reco_requests_total",
    "Requêtes de recommandation",
    ["arm", "algo"],
)

CLICKS = Counter(
    "reco_clicks_total",
    "Clics (feedback) enregistrés",
    ["arm"],
)

LATENCY = Histogram(
    "reco_latency_seconds",
    "Latence de /recommend",
    ["arm"],
)


def load_model(algo, models_dir):
    """Charge le modèle depuis MLflow ou, en repli, depuis models/."""

    if os.environ.get("USE_REGISTRY") == "1":
        try:
            import mlflow

            client = mlflow.tracking.MlflowClient()
            reg = os.environ.get("REGISTERED_MODEL", "recommender")

            versions = [
                v
                for v in client.search_model_versions(f"name='{reg}'")
                if v.tags.get("algo") == algo
            ]

            latest = max(versions, key=lambda v: int(v.version))
            local = mlflow.artifacts.download_artifacts(
                artifact_uri=latest.source
            )

            return joblib.load(Path(local) / f"{algo}.joblib")

        except Exception as exc:
            print(
                f"[api] registre indisponible pour {algo} "
                f"({exc}); repli sur {models_dir}"
            )

    return joblib.load(Path(models_dir) / f"{algo}.joblib")


class Feedback(BaseModel):
    user_id: int = Field(ge=0)
    item_id: int = Field(ge=0)
    request_id: str


def create_app(models_dir=None, serving_path=None, log_path=None):

    models_dir = Path(
        models_dir or os.environ.get("MODELS_DIR", "models")
    )

    serving_path = Path(
        serving_path or os.environ.get(
            "SERVING_CONFIG",
            "serving/serving.json",
        )
    )

    log_path = Path(
        log_path or os.environ.get(
            "AB_LOG",
            "logs/ab_events.jsonl",
        )
    )

    lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app):

        cfg = dict(DEFAULT_SERVING)

        if serving_path.exists():
            cfg.update(json.loads(serving_path.read_text()))

        app.state.cfg = cfg

        app.state.models = {
            "control": load_model(cfg["champion"], models_dir),
            "challenger": load_model(cfg["challenger"], models_dir),
        }

        app.state.algos = {
            "control": cfg["champion"],
            "challenger": cfg["challenger"],
        }

        items = app.state.models["control"].items

        app.state.titles = dict(
            zip(
                items["item_id"].astype(int),
                items["title"],
                strict=True,
            )
        )

        yield

    app = FastAPI(
        title="P7 - Recommandation avec test A/B",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS configuration: allow the React frontend to access the API.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def log_event(event):

        event["ts"] = time.time()

        with lock:
            log_path.parent.mkdir(parents=True, exist_ok=True)

            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")

    def read_events():

        if not log_path.exists():
            return []

        with lock:
            return [
                json.loads(line)
                for line in log_path.read_text().splitlines()
                if line
            ]

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/ready")
    def ready():
        return {
            "status": "ready",
            "algos": app.state.algos,
        }

    @app.get("/config")
    def config():
        return app.state.cfg

    @app.get("/recommend/{user_id}")
    def recommend(
        user_id: int = PathParam(ge=0),
        k: int = Query(10, ge=1, le=50),
    ):

        start = time.perf_counter()

        cfg = app.state.cfg

        arm = assign_arm(
            user_id,
            cfg["challenger_share"],
            cfg["salt"],
        )

        model = app.state.models[arm]

        ids = model.recommend(user_id, k)

        request_id = uuid.uuid4().hex

        algo = app.state.algos[arm]

        log_event({
            "type": "impression",
            "request_id": request_id,
            "user_id": user_id,
            "arm": arm,
            "algo": algo,
            "items": ids,
        })

        REQUESTS.labels(arm, algo).inc()

        LATENCY.labels(arm).observe(
            time.perf_counter() - start
        )

        return {
            "request_id": request_id,
            "user_id": user_id,
            "arm": arm,
            "algo": algo,
            "fallback": user_id not in model.user_index,
            "items": [
                {
                    "item_id": i,
                    "title": app.state.titles.get(i, ""),
                }
                for i in ids
            ],
        }

    @app.post("/feedback", status_code=202)
    def feedback(fb: Feedback):

        cfg = app.state.cfg

        arm = assign_arm(
            fb.user_id,
            cfg["challenger_share"],
            cfg["salt"],
        )

        log_event({
            "type": "click",
            "request_id": fb.request_id,
            "user_id": fb.user_id,
            "item_id": fb.item_id,
            "arm": arm,
        })

        CLICKS.labels(arm).inc()

        return {
            "status": "recorded",
            "arm": arm,
        }

    @app.get("/ab/summary")
    def ab_summary():
        return summarize(read_events())

    app.mount("/metrics", make_asgi_app())

    return app


app = create_app()
