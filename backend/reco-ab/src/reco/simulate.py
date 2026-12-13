"""Rejoue le jeu de test comme trafic : chaque utilisateur demande des recommandations ;
il « clique » si un item recommandé figure parmi ses positifs mis de côté (replay évaluation).
Cette simulation remplace du vrai trafic : à signaler comme limite dans le rapport."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--n-users", type=int, default=500)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    test = pd.read_csv("data/processed/test.csv")
    liked = test.groupby("user_id")["item_id"].apply(set)
    rng = np.random.default_rng(args.seed)
    users = rng.choice(liked.index.to_numpy(), size=min(args.n_users, len(liked)), replace=False)

    for u in users:
        r = requests.get(f"{args.url}/recommend/{int(u)}", params={"k": args.k}, timeout=10).json()
        hits = [i["item_id"] for i in r["items"] if i["item_id"] in liked[u]]
        if hits:
            requests.post(f"{args.url}/feedback", timeout=10, json={
                "user_id": int(u), "item_id": int(hits[0]), "request_id": r["request_id"]})

    summary = requests.get(f"{args.url}/ab/summary", timeout=10).json()
    Path("reports").mkdir(exist_ok=True)
    Path("reports/ab_report.json").write_text(json.dumps(summary, indent=2))
    c, ch = summary["arms"]["control"], summary["arms"]["challenger"]
    md = [
        "## Résultats du test A/B (trafic simulé)", "",
        "| Bras | Modèle | Impressions | Clics | CTR |", "|---|---|---|---|---|",
        f"| control | {c['algo']} | {c['impressions']} | {c['clicks']} | {c['ctr']:.3f} |",
        f"| challenger | {ch['algo']} | {ch['impressions']} | {ch['clicks']} | {ch['ctr']:.3f} |",
        "",
        f"z = {summary['z']}, p = {summary['p_value']}, "
        f"significatif (alpha={summary['alpha']}) : {summary['significant']}, "
        f"vainqueur : {summary['winner']}",
    ]
    Path("reports/ab_report.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
