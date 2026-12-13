"""Métriques hors ligne de recommandation (top-k)."""
import math


def evaluate(model, test, k=10):
    relevant = test.groupby("user_id")["item_id"].apply(set)
    hit = prec = rec = ndcg = 0.0
    covered = set()
    for user, rel in relevant.items():
        recs = model.recommend(user, k)
        covered.update(recs)
        flags = [1 if i in rel else 0 for i in recs]
        n_hit = sum(flags)
        hit += 1.0 if n_hit else 0.0
        prec += n_hit / k
        rec += n_hit / len(rel)
        dcg = sum(f / math.log2(r + 2) for r, f in enumerate(flags))
        idcg = sum(1 / math.log2(r + 2) for r in range(min(len(rel), k)))
        ndcg += dcg / idcg
    n = max(len(relevant), 1)
    return {
        "hit_rate_at_k": hit / n,
        "precision_at_k": prec / n,
        "recall_at_k": rec / n,
        "ndcg_at_k": ndcg / n,
        "coverage": len(covered) / len(model.item_ids),
        "n_users": int(len(relevant)),
    }
