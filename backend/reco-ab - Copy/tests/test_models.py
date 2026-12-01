import pytest

from reco.metrics import evaluate
from reco.models import build_model

ALGOS = ["popularity", "svd", "content", "hybrid"]


@pytest.fixture(scope="module")
def fitted(data, params):
    train, _, items = data
    return {a: build_model(a, params).fit(train, items) for a in ALGOS}


@pytest.mark.parametrize("algo", ALGOS)
def test_output_format(fitted, data, algo):
    train, _, _ = data
    user = int(train["user_id"].iloc[0])
    recs = fitted[algo].recommend(user, 10)
    assert len(recs) == 10
    assert len(set(recs)) == 10                       # pas de doublon
    assert all(isinstance(i, int) for i in recs)
    seen = set(train.loc[train["user_id"] == user, "item_id"])
    assert not seen & set(recs)                       # jamais d'item déjà vu


@pytest.mark.parametrize("algo", ALGOS)
def test_unknown_user_falls_back(fitted, algo):
    assert len(fitted[algo].recommend(10_000_000, 5)) == 5


@pytest.mark.parametrize("algo", ALGOS)
def test_deterministic(fitted, algo):
    assert fitted[algo].recommend(1, 10) == fitted[algo].recommend(1, 10)


def test_model_validation_threshold(fitted, data):
    """Validation du modèle : seuil de performance et cohérence entre modèles."""
    _, test, _ = data
    res = {a: evaluate(fitted[a], test, 10) for a in ALGOS}
    assert res["hybrid"]["hit_rate_at_k"] >= 0.25
    assert res["svd"]["hit_rate_at_k"] >= res["popularity"]["hit_rate_at_k"]
    assert res["hybrid"]["hit_rate_at_k"] >= res["popularity"]["hit_rate_at_k"]
    for m in res.values():
        assert 0 <= m["coverage"] <= 1
