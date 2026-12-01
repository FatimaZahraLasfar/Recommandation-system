import json

import joblib
import pytest
from fastapi.testclient import TestClient

from reco.api import create_app
from reco.models import build_model


@pytest.fixture()
def client(tmp_path, data, params):
    train, _, items = data
    models = tmp_path / "models"
    models.mkdir()
    for algo in ("popularity", "svd"):
        joblib.dump(build_model(algo, params).fit(train, items), models / f"{algo}.joblib")
    serving = tmp_path / "serving.json"
    serving.write_text(json.dumps({"champion": "popularity", "challenger": "svd",
                                   "challenger_share": 0.5, "salt": "t"}))
    app = create_app(models, serving, tmp_path / "events.jsonl")
    with TestClient(app) as c:
        yield c


def test_health_and_ready(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json()["algos"] == {"control": "popularity", "challenger": "svd"}


def test_recommend_returns_k_items(client):
    r = client.get("/recommend/1", params={"k": 5}).json()
    assert len(r["items"]) == 5
    assert r["arm"] in ("control", "challenger")


def test_same_user_same_arm(client):
    arms = {client.get("/recommend/7").json()["arm"] for _ in range(5)}
    assert len(arms) == 1


def test_invalid_k_rejected(client):
    assert client.get("/recommend/1", params={"k": 0}).status_code == 422
    assert client.get("/recommend/1", params={"k": 500}).status_code == 422


def test_unknown_user_uses_fallback(client):
    assert client.get("/recommend/9999999").json()["fallback"] is True


def test_feedback_flows_into_summary(client):
    rec = client.get("/recommend/3").json()
    resp = client.post("/feedback", json={"user_id": 3, "item_id": rec["items"][0]["item_id"],
                                          "request_id": rec["request_id"]})
    assert resp.status_code == 202
    s = client.get("/ab/summary").json()
    assert s["arms"][rec["arm"]]["impressions"] == 1
    assert s["arms"][rec["arm"]]["clicks"] == 1


def test_prometheus_metrics_exposed(client):
    client.get("/recommend/1")
    assert "reco_requests_total" in client.get("/metrics/").text
