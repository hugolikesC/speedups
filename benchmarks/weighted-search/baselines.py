"""Count uncompressed bytes read to find a first hit, or rule all files out."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from fixture import load


def _permutation(order, n):
    if (len(order) != n or any(type(i) is not int for i in order)
            or set(order) != set(range(n))):
        raise ValueError("expected a zero-based permutation of all blocks")


def _cost(costs, order, hits):
    total = 0
    for i in order:
        total += costs[i]
        if i in hits:
            break
    return total


def _scores(values):
    best = min(values.values())
    return {
        "by_order": values,
        "natural": values["natural"],
        "best": best,
        "best_orders": [k for k, value in values.items() if value == best],
        # Exact expected cost when the draw is uniform over supplied orders.
        "uniform_fraction": [sum(values.values()), len(values)],
    }


def evaluate(data, extra_order=None):
    """Score the supplied orders and optionally one extra permutation.

    The extra order is kept outside all baseline minima and expectations.
    """
    costs = data["costs"]
    orders = data["orders"]
    for order in orders.values():
        _permutation(order, len(costs))
    if extra_order is not None:
        _permutation(extra_order, len(costs))
    rows = []
    for q in data["queries"]:
        hits = set(q["hits"])
        row = {"name": q["name"], "family": q["family"], "matches": len(hits)}
        row.update(_scores({k: _cost(costs, order, hits) for k, order in orders.items()}))
        if extra_order is not None:
            row["extra"] = _cost(costs, extra_order, hits)
        rows.append(row)

    def totals(group):
        out = _scores({k: sum(r["by_order"][k] for r in group) for k in orders})
        out.update(queries=len(group), misses=sum(r["matches"] == 0 for r in group),
                   best_per_query=sum(r["best"] for r in group))
        if extra_order is not None:
            out["extra"] = sum(r["extra"] for r in group)
        return out

    families = dict.fromkeys(q["family"] for q in data["queries"])
    return {"all": totals(rows),
            "families": {f: totals([r for r in rows if r["family"] == f]) for f in families},
            "queries": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extra", type=Path, help="JSON array of block IDs in visit order")
    args = parser.parse_args()
    extra = json.loads(args.extra.read_text(encoding="utf-8")) if args.extra else None
    print(json.dumps(evaluate(load(), extra), indent=2))
