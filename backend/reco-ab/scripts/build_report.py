"""Construit le rapport Markdown posté par CML dans la pull request.
Usage : python scripts/build_report.py <dossier metrics_<n>.json> <baseline.json> <sortie.md>"""
import json
import sys
from pathlib import Path


def main(out_dir, baseline_path, output):
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    files = sorted(
        out_path.glob("metrics_*.json"),
        key=lambda p: int(p.stem.split("_")[1])
    )

    if not files:
        raise SystemExit(
            f"No experiment metrics found in {out_path}. "
            "Expected metrics_10.json, metrics_20.json, metrics_50.json."
        )
    baseline = json.loads(Path(baseline_path).read_text()) if Path(baseline_path).exists() else {}
    lines = ["## Rapport d'expériences CML", "",
             "Chaque configuration fait varier `svd.n_factors`. "
             "Δ pop = écart au modèle naïf (popularité) ; Δ réf = écart à la référence versionnée "
             "(`baseline/metrics.json`).", ""]
    curve = []
    for f in files:
        n = int(f.stem.split("_")[1])
        res = json.loads(f.read_text())
        pop = res.get("popularity", {}).get("hit_rate_at_k", 0.0)
        lines += [f"### n_factors = {n}", "",
                  "| Modèle | hit@k | ndcg@k | coverage | Δ pop | Δ réf |", "|---|---|---|---|---|---|"]
        for algo, m in res.items():
            ref = baseline.get(algo, {}).get("hit_rate_at_k")
            d_ref = f"{m['hit_rate_at_k'] - ref:+.3f}" if ref is not None else "n/a"
            lines.append(f"| {algo} | {m['hit_rate_at_k']:.3f} | {m['ndcg_at_k']:.3f} | "
                         f"{m['coverage']:.3f} | {m['hit_rate_at_k'] - pop:+.3f} | {d_ref} |")
        lines.append("")
        svd_hit = res.get("svd", {}).get("hit_rate_at_k", 0)
        hybrid_hit = res.get("hybrid", {}).get("hit_rate_at_k", 0)
        curve.append((n, svd_hit, hybrid_hit))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 3.5))
        ax.plot([c[0] for c in curve], [c[1] for c in curve], marker="o", label="svd")
        ax.plot([c[0] for c in curve], [c[2] for c in curve], marker="o", label="hybrid")
        ax.set_xlabel("n_factors"); ax.set_ylabel("hit_rate@k"); ax.legend()
        fig.tight_layout(); fig.savefig(Path(out_dir) / "compare.png", dpi=120)
    except Exception as exc:  # le rapport texte reste valide sans figure
        print("figure ignorée :", exc)
    Path(output).write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
