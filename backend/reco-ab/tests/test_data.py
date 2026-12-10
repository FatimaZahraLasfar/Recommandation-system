import io
import zipfile

from reco import data as reco_data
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


def _make_ml100k_test_archive():
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "ml-100k/u.data",
            "1\t1\t5\t874965758\n2\t1\t4\t874965759\n",
        )

        genre_flags = ["1"] + ["0"] * (len(reco_data.GENRES) - 1)
        item_row = (
            "1|Toy Story (1995)|01-Jan-1995||http://example.com|"
            + "|".join(genre_flags)
            + "\n"
        )
        archive.writestr("ml-100k/u.item", item_row)

    return buffer.getvalue()


def test_download_ml100k_uses_local_archive(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    archive_bytes = _make_ml100k_test_archive()
    (tmp_path / "ml-100k.zip").write_bytes(archive_bytes)

    def unexpected_download(*args, **kwargs):
        raise AssertionError("Network download should not be called.")

    monkeypatch.setattr(reco_data.urllib.request, "urlopen", unexpected_download)

    ratings, items = reco_data.download_ml100k()

    assert len(ratings) == 2
    assert ratings["user_id"].tolist() == [1, 2]
    assert items.loc[0, "title"] == "Toy Story (1995)"
    assert list(items.columns) == ["item_id", "title"] + reco_data.GENRES


def test_download_ml100k_downloads_when_archive_is_missing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    archive_bytes = _make_ml100k_test_archive()
    calls = []

    def fake_urlopen(url, timeout):
        calls.append((url, timeout))
        return io.BytesIO(archive_bytes)

    monkeypatch.setattr(reco_data.urllib.request, "urlopen", fake_urlopen)

    ratings, items = reco_data.download_ml100k()

    assert calls == [(reco_data.URL, 120)]
    assert len(ratings) == 2
    assert items.loc[0, "title"] == "Toy Story (1995)"
    assert not (tmp_path / "ml-100k.zip").exists()
