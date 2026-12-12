import pytest

from reco.data import make_synthetic, split


@pytest.fixture(scope="session")
def data():
    ratings, items = make_synthetic(seed=0)
    train, test = split(ratings, positive_threshold=4, test_items_per_user=3)
    return train, test, items


@pytest.fixture(scope="session")
def params():
    return {
        "data": {"positive_threshold": 4, "seed": 0},
        "svd": {"n_factors": 20},
        "content": {"pop_tiebreak": 0.001},
        "hybrid": {"w_svd": 0.7, "w_content": 0.3},
    }
