"""Garde-fou qualité exécuté en CI après le pipeline : échoue si les métriques réelles régressent."""
import json
from pathlib import Path

import pytest

METRICS = Path("metrics/metrics.json")


@pytest.mark.skipif(not METRICS.exists(), reason="pipeline non exécuté")
def test_trained_models_beat_naive_baseline():
    m = json.loads(METRICS.read_text())
    best = max(m[a]["hit_rate_at_k"] for a in m if a != "popularity")
    assert best >= m["popularity"]["hit_rate_at_k"]
    assert best > 0.05
