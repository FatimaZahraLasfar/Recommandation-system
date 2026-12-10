"""Téléchargement, génération synthétique et préparation des données."""
import argparse
import io
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from .config import load_params

URL = "https://files.grouplens.org/datasets/movielens/ml-100k.zip"
GENRES = [
    "unknown", "Action", "Adventure", "Animation", "Children's", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "Musical", "Mystery",
    "Romance", "Sci-Fi", "Thriller", "War", "Western",
]
RAW = Path("data/raw")
PROCESSED = Path("data/processed")


def make_synthetic(n_users=400, n_items=300, n_genres=8, seed=42):
    """Jeu de données synthétique avec structure de goûts par genre (tests, CI rapide)."""
    rng = np.random.default_rng(seed)
    genre_cols = [f"genre_{i}" for i in range(n_genres)]
    g = (rng.random((n_items, n_genres)) < 0.25).astype(int)
    empty = np.where(g.sum(axis=1) == 0)[0]
    g[empty, rng.integers(0, n_genres, len(empty))] = 1
    taste = rng.dirichlet(np.full(n_genres, 0.3), n_users)
    affinity = taste @ g.T
    affinity = affinity / affinity.max(axis=1, keepdims=True)
    popularity = 0.2 + rng.random(n_items) ** 2
    rows = []
    for u in range(n_users):
        n = min(int(rng.integers(25, 60)), n_items)
        p = (affinity[u] + 0.05) * popularity
        chosen = rng.choice(n_items, size=n, replace=False, p=p / p.sum())
        ts = rng.permutation(n)
        for rank, i in enumerate(chosen):
            r = int(np.clip(np.round(1 + 4 * affinity[u, i] + rng.normal(0, 0.6)), 1, 5))
            rows.append((u + 1, int(i) + 1, r, int(ts[rank])))
    ratings = pd.DataFrame(rows, columns=["user_id", "item_id", "rating", "timestamp"])
    items = pd.DataFrame(
        {"item_id": np.arange(1, n_items + 1), "title": [f"Item {i}" for i in range(1, n_items + 1)]}
    )
    for j, col in enumerate(genre_cols):
        items[col] = g[:, j]
    return ratings, items


def download_ml100k():
    archive_path = Path("ml-100k.zip")

    if archive_path.exists():
        archive = archive_path
        print(f"Using local MovieLens archive: {archive_path.resolve()}")
    else:
        print(f"Downloading MovieLens 100K from {URL}")
        with urllib.request.urlopen(URL, timeout=120) as response:
            archive = io.BytesIO(response.read())

    with zipfile.ZipFile(archive, "r") as z:
        ratings = pd.read_csv(
            z.open("ml-100k/u.data"),
            sep="\t",
            names=["user_id", "item_id", "rating", "timestamp"],
        )
        cols = ["item_id", "title", "release_date", "video_release", "imdb_url"] + GENRES
        items = pd.read_csv(
            z.open("ml-100k/u.item"),
            sep="|",
            names=cols,
            encoding="latin-1",
        )

    return ratings, items[["item_id", "title"] + GENRES]


def split(ratings, positive_threshold=4, test_items_per_user=3, min_extra_positives=5):
    """Découpage temporel par utilisateur : les derniers positifs forment le jeu de test."""
    ratings = ratings.sort_values(["user_id", "timestamp"], kind="stable").reset_index(drop=True)
    pos = ratings[ratings["rating"] >= positive_threshold]
    n_pos = pos.groupby("user_id")["item_id"].transform("size")
    rank_from_end = pos.groupby("user_id").cumcount(ascending=False)
    is_test = (rank_from_end < test_items_per_user) & (
        n_pos >= test_items_per_user + min_extra_positives
    )
    test = pos[is_test]
    train = ratings.drop(test.index)
    return train.reset_index(drop=True), test.reset_index(drop=True)


def download(params):
    RAW.mkdir(parents=True, exist_ok=True)
    if params["data"]["dataset"] == "synthetic":
        ratings, items = make_synthetic(seed=params["data"]["seed"])
    else:
        ratings, items = download_ml100k()
    ratings.to_csv(RAW / "ratings.csv", index=False)
    items.to_csv(RAW / "items.csv", index=False)
    print(f"raw: {len(ratings)} notes, {len(items)} items")


def prepare(params):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    ratings = pd.read_csv(RAW / "ratings.csv")
    items = pd.read_csv(RAW / "items.csv")
    d = params["data"]
    train, test = split(ratings, d["positive_threshold"], d["test_items_per_user"])
    train.to_csv(PROCESSED / "train.csv", index=False)
    test.to_csv(PROCESSED / "test.csv", index=False)
    items.to_csv(PROCESSED / "items.csv", index=False)
    print(f"train: {len(train)}, test: {len(test)} ({test['user_id'].nunique()} utilisateurs)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["download", "prepare"])
    args = parser.parse_args()
    params = load_params()
    {"download": download, "prepare": prepare}[args.command](params)


if __name__ == "__main__":
    main()
