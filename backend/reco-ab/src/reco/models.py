"""Trois familles de recommandeurs + baseline, avec une interface commune :
fit(train, items) puis recommend(user_id, k) -> liste d'item_id."""
import numpy as np
from scipy import sparse
from sklearn.decomposition import TruncatedSVD


def _minmax(x):
    lo, hi = x.min(), x.max()
    return np.zeros_like(x, dtype=float) if hi - lo < 1e-12 else (x - lo) / (hi - lo)


class Recommender:
    name = "base"

    def __init__(self, positive_threshold=4):
        self.thr = positive_threshold

    def fit(self, train, items):
        self.items = items.reset_index(drop=True)
        self.item_ids = self.items["item_id"].to_numpy()
        self.item_index = {int(i): j for j, i in enumerate(self.item_ids)}
        self.user_ids = np.sort(train["user_id"].unique())
        self.user_index = {int(u): j for j, u in enumerate(self.user_ids)}
        rows = train["user_id"].map(self.user_index).to_numpy()
        cols = train["item_id"].map(self.item_index).to_numpy()
        shape = (len(self.user_ids), len(self.item_ids))
        self.seen = sparse.csr_matrix((np.ones(len(train)), (rows, cols)), shape=shape)
        pos = (train["rating"] >= self.thr).to_numpy()
        self.liked = sparse.csr_matrix((np.ones(pos.sum()), (rows[pos], cols[pos])), shape=shape)
        self.popularity = np.asarray(self.liked.sum(axis=0)).ravel().astype(float)
        self._fit()
        return self

    def _fit(self):
        pass

    def _scores(self, uidx):
        return self.popularity

    def recommend(self, user_id, k=10):
        uidx = self.user_index.get(int(user_id))
        if uidx is None:  # utilisateur inconnu : repli sur la popularité
            scores, seen = self.popularity.copy(), np.array([], dtype=int)
        else:
            scores, seen = np.array(self._scores(uidx), dtype=float), self.seen[uidx].indices
        scores[seen] = -np.inf
        order = np.argsort(-scores, kind="stable")[:k]
        return [int(self.item_ids[j]) for j in order if np.isfinite(scores[j])]


class PopularityRecommender(Recommender):
    name = "popularity"


class SVDRecommender(Recommender):
    """Filtrage collaboratif par factorisation (TruncatedSVD) de la matrice des positifs."""

    name = "svd"

    def __init__(self, positive_threshold=4, n_factors=50, seed=42):
        super().__init__(positive_threshold)
        self.n_factors, self.seed = n_factors, seed

    def _fit(self):
        n = max(1, min(self.n_factors, min(self.liked.shape) - 1))
        self.svd = TruncatedSVD(n_components=n, random_state=self.seed)
        self.user_factors = self.svd.fit_transform(self.liked)

    def _scores(self, uidx):
        return self.user_factors[uidx] @ self.svd.components_


class ContentRecommender(Recommender):
    """Fondé sur le contenu : similarité cosinus entre profil de genres et items."""

    name = "content"

    def __init__(self, positive_threshold=4, pop_tiebreak=0.001):
        super().__init__(positive_threshold)
        self.pop_tiebreak = pop_tiebreak

    def _fit(self):
        cols = [c for c in self.items.columns if c not in ("item_id", "title")]
        g = self.items[cols].to_numpy(dtype=float)
        norms = np.linalg.norm(g, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self.g = g / norms

    def _scores(self, uidx):
        liked = self.liked[uidx].indices
        tiebreak = self.pop_tiebreak * _minmax(self.popularity)
        if len(liked) == 0:
            return self.popularity
        profile = self.g[liked].mean(axis=0)
        norm = np.linalg.norm(profile)
        if norm == 0:
            return self.popularity
        return self.g @ (profile / norm) + tiebreak


class HybridRecommender(Recommender):
    """Combinaison pondérée des scores normalisés SVD et contenu."""

    name = "hybrid"

    def __init__(self, positive_threshold=4, n_factors=50, seed=42, w_svd=0.7, w_content=0.3):
        super().__init__(positive_threshold)
        self.n_factors, self.seed = n_factors, seed
        self.w_svd, self.w_content = w_svd, w_content

    def fit(self, train, items):
        self.svd = SVDRecommender(self.thr, self.n_factors, self.seed).fit(train, items)
        self.content = ContentRecommender(self.thr).fit(train, items)
        return super().fit(train, items)

    def _scores(self, uidx):
        return self.w_svd * _minmax(self.svd._scores(uidx)) + self.w_content * _minmax(
            self.content._scores(uidx)
        )


def build_model(name, params):
    thr = params["data"]["positive_threshold"]
    seed = params["data"]["seed"]
    if name == "popularity":
        return PopularityRecommender(thr)
    if name == "svd":
        return SVDRecommender(thr, seed=seed, **params.get("svd", {}))
    if name == "content":
        return ContentRecommender(thr, **params.get("content", {}))
    if name == "hybrid":
        return HybridRecommender(
            thr, n_factors=params.get("svd", {}).get("n_factors", 50), seed=seed,
            **params.get("hybrid", {}),
        )
    raise ValueError(f"modèle inconnu : {name}")
