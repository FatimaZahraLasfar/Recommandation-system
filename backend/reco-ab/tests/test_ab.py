from reco.ab import assign_arm, summarize, two_proportion_ztest


def test_assignment_is_stable():
    assert all(assign_arm(u, 0.5) == assign_arm(u, 0.5) for u in range(200))


def test_assignment_split_is_balanced():
    n = sum(assign_arm(u, 0.5) == "challenger" for u in range(4000))
    assert 0.45 < n / 4000 < 0.55


def test_extreme_shares():
    assert all(assign_arm(u, 0.0) == "control" for u in range(100))
    assert all(assign_arm(u, 1.0) == "challenger" for u in range(100))


def test_ztest_detects_difference():
    z, p = two_proportion_ztest(100, 1000, 160, 1000)
    assert z > 0 and p < 0.01


def test_ztest_no_difference():
    _, p = two_proportion_ztest(100, 1000, 100, 1000)
    assert p > 0.9


def test_summarize_counts_each_request_once():
    events = [
        {"type": "impression", "arm": "control", "algo": "popularity", "request_id": "a"},
        {"type": "impression", "arm": "challenger", "algo": "svd", "request_id": "b"},
        {"type": "click", "arm": "challenger", "request_id": "b"},
        {"type": "click", "arm": "challenger", "request_id": "b"},
    ]
    s = summarize(events)
    assert s["arms"]["challenger"]["clicks"] == 1
    assert s["arms"]["control"]["clicks"] == 0
    assert s["arms"]["challenger"]["ctr"] == 1.0
