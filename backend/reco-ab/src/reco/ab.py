"""Affectation déterministe aux bras A/B et analyse statistique des résultats."""
import hashlib
import math


def assign_arm(user_id, challenger_share, salt="ab-v1"):
    """Hachage stable : un utilisateur reste toujours dans le même bras."""
    digest = hashlib.md5(f"{salt}:{user_id}".encode()).hexdigest()
    bucket = int(digest[:8], 16) / 0xFFFFFFFF
    return "challenger" if bucket < challenger_share else "control"


def two_proportion_ztest(x1, n1, x2, n2):
    """Test z bilatéral de deux proportions. Retourne (z, p) ou None."""
    if n1 == 0 or n2 == 0:
        return None
    p1, p2, pooled = x1 / n1, x2 / n2, (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return 0.0, 1.0
    z = (p2 - p1) / se
    return z, math.erfc(abs(z) / math.sqrt(2))


def summarize(events, alpha=0.05):
    arms = {a: {"impressions": 0, "clicks": 0, "algo": None} for a in ("control", "challenger")}
    clicked = set()
    for e in events:
        if e["type"] == "impression":
            arms[e["arm"]]["impressions"] += 1
            arms[e["arm"]]["algo"] = e["algo"]
        elif e["type"] == "click" and e["request_id"] not in clicked:
            clicked.add(e["request_id"])
            arms[e["arm"]]["clicks"] += 1
    for a in arms.values():
        a["ctr"] = a["clicks"] / a["impressions"] if a["impressions"] else 0.0
    test = two_proportion_ztest(
        arms["control"]["clicks"], arms["control"]["impressions"],
        arms["challenger"]["clicks"], arms["challenger"]["impressions"],
    )
    z, p = test if test else (None, None)
    significant = p is not None and p < alpha
    winner = None
    if significant:
        winner = "challenger" if arms["challenger"]["ctr"] > arms["control"]["ctr"] else "control"
    return {"arms": arms, "z": z, "p_value": p, "alpha": alpha,
            "significant": significant, "winner": winner}
