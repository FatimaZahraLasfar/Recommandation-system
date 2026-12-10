from reco.data import make_synthetic


def test_synthetic_schema():
    ratings, items = make_synthetic(n_users=20, n_items=30, seed=1)
    assert list(ratings.columns) == ["user_id", "item_id", "rating", "timestamp"]
    assert ratings["rating"].between(1, 5).all()
    assert {"item_id", "title"} <= set(items.columns)


def test_split_has_no_leakage(data):
    train, test, _ = data
    train_pairs = set(zip(train["user_id"], train["item_id"], strict=True))
    test_pairs = set(zip(test["user_id"], test["item_id"], strict=True))
    assert not train_pairs & test_pairs


def test_split_only_positives_and_bounded(data):
    _, test, _ = data
    assert (test["rating"] >= 4).all()
    assert test.groupby("user_id").size().max() <= 3
    assert len(test) > 0
