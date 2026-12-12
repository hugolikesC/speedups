"""Tiny independent replay checks for the synthetic versioned workloads."""

import ast
from collections import Counter
from dataclasses import replace
import json

if __package__:
    from .workload import Config, edits, generate
else:
    from workload import Config, edits, generate


def _replay(cfg):
    """Rebuild each version solely from its parent and its appended events."""
    docs, depths, tips = [], [], {}
    routes = Counter()
    for seq, item in enumerate(generate(cfg)):
        assert json.loads(json.dumps(item, allow_nan=False, ensure_ascii=False)) == item
        parent, meta = item["parent"], item["metadata"]
        route, branch = meta["route"], meta["branch"]
        routes[route] += 1
        assert item["seq"] == seq and -1 <= parent < seq
        assert (parent == -1) == (seq == 0)
        assert meta["depth"] == (depths[parent] + 1 if seq else 1)
        if route == "root":
            assert seq == 0 and branch == 0
        elif route == "append":
            assert parent == seq - 1 == tips[branch]
        elif route == "branch":
            assert branch not in tips and 1 < seq - parent <= cfg.history_window
        else:
            assert route == "revisit" and tips[branch] == parent < seq - 1
        if cfg.append_only:
            assert parent == seq - 1 and branch == 0

        lines = docs[parent].splitlines(keepends=True) if seq else []
        snapshots = 0
        for event in item["append"]:
            if event["type"] == "document.snapshot":
                snapshots += 1
                if not seq:
                    lines = event["content"].splitlines(keepends=True)
                assert "".join(lines) == event["content"]
            else:
                assert seq and event["type"] == "document.splice"
                start, removed = event["at"], event["remove"]
                assert 0 <= start <= start + removed <= len(lines)
                assert all(isinstance(x, str) and x.endswith("\n") for x in event["lines"])
                lines[start:start + removed] = event["lines"]
        assert snapshots == int(not seq or cfg.snapshots)
        text = "".join(lines)
        if cfg.document == "inventory":
            records = [json.loads(line) for line in lines]
            assert len({r["sku"] for r in records}) == len(records) == meta["records"]
            assert all(r["units"] >= 0 and r["reorder"] == (r["units"] < 20) for r in records)
        elif cfg.document == "source":
            tree = ast.parse(text, feature_version=(3, 10))
            assert len(tree.body[0].value.keys) == meta["records"]
        else:
            assert text.startswith("# Stock on hand\n") and len(lines) == meta["records"] + 4
        docs.append(text)
        depths.append(meta["depth"])
        tips[branch] = seq
    assert len(docs) == cfg.turns
    return [s.encode("utf-8") for s in docs], routes


def run():
    if not __debug__:
        raise RuntimeError("Run these checks with assertions enabled.")
    for invalid in ({"turns": -1}, {"turns": True}, {"document_bytes": -1},
                    {"seed": 2.1}, {"edit_lines": 0}, {"edit_sites": 0}, {"site_seed": "a"},
                    {"history_window": 1}, {"max_branches": 0}, {"document": "missing"},
                    {"branch_rate": -1}, {"repeat_rate": float("nan")}, {"revisit_rate": 1.1},
                    {"snapshots": "yes"}, {"append_only": 1}):
        try:
            Config(**invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(invalid)

    zero = Config(1, 0, 0)
    assert list(generate(zero)) == [] and list(edits(zero)) == [b""]
    cfg = Config(7, 64, 512)
    original = list(generate(cfg))
    assert original == list(generate(cfg))
    assert original != list(generate(replace(cfg, seed=8)))
    reference, routes = _replay(cfg)
    assert set(routes) == {"root", "append", "branch", "revisit"}
    assert _replay(replace(cfg, snapshots=False))[0] == reference
    assert {v["append"][0]["operation"] for v in original[1:]} == {
        "adjust", "relocate", "reorder", "append", "insert", "remove", "unchanged"}

    # Caller mutations cannot alter a future event or a saved document.
    stream = generate(cfg)
    next(stream)["append"][0]["content"] = "mutated"
    assert list(stream) == original[1:]
    assert len(set(edits(replace(cfg, repeat_rate=1)))) == 1

    cases = 0
    for kind in ("inventory", "markdown", "source"):
        for size in (0, 1, 1024):
            for sites in (1, 3):
                c = Config(12, 12, size, document=kind, append_only=True,
                           edit_sites=sites, site_seed=25)
                bodies = list(edits(c))
                assert len(bodies) == c.turns + 1
                assert all(type(b) is bytes for b in bodies)
                assert size <= len(bodies[0]) < size + 200
                assert _replay(c)[0] == bodies[:-1]
                assert _replay(replace(c, snapshots=False))[0] == bodies[:-1]
                cases += 1

    sparse = Config(19, 12, 2048, edit_sites=4, site_seed=42, repeat_rate=0,
                    branch_rate=1, max_branches=2, history_window=3)
    images, forks = _replay(sparse)
    assert forks["branch"] == sparse.turns - 2
    assert _replay(replace(sparse, snapshots=False))[0] == images
    assert images != _replay(replace(sparse, site_seed=43))[0]
    for text in ("Café", "Cafe\u0301", "🎁", "木の匙"):
        assert text.encode("utf-8") in images[0]
    for version in list(generate(sparse))[1:]:
        changes = version["append"][:-1]
        assert len(changes) == 4
        assert all(e["remove"] == len(e["lines"]) > 0 for e in changes)
        assert all(x["at"] + x["remove"] <= y["at"] for x, y in zip(changes, changes[1:]))

    return {"linear_cases": cases, "branched_versions": len(reference),
            "routes": dict(routes), "multi_site_versions": len(images)}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
