"""Fast deterministic checks for the repeated JSON record fixtures."""

import json
import random

if __package__:
    from .workloads import generate_workloads
else:
    from workloads import generate_workloads


def _check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def _encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def run():
    state = random.getstate()
    rows = generate_workloads()
    _check(len(rows) == 24 and rows == generate_workloads(24, 17, 1), "defaults")
    _check(_encode(rows) == _encode(generate_workloads()), "byte stability")
    _check(json.loads(_encode(rows)) == rows, "JSON round trip")
    _check(rows != generate_workloads(seed=-19), "seed variation")
    _check(random.getstate() == state, "global random state")
    for n in (0, 1, 5, 6, 7, 23, 24, 25):
        result = generate_workloads(n)
        _check(len(result) == n and result[:24] == rows[:n], ("count", n))

    names = ("logs", "documents", "configs", "measurements", "tiny", "tiny_pair")
    _check(len({row["request_id"] for row in rows}) == len(rows), "unique identifiers")
    for i, row in enumerate(rows):
        _check(set(row) == {"workload", "request_id", "prefix", "suffix"}, ("fields", i))
        _check(row["workload"] == names[i % len(names)], ("interleaving", i))
        for key in ("prefix", "suffix"):
            part = row[key]
            _check(isinstance(part, list) and part and all(isinstance(x, dict) and x for x in part),
                   ("record shape", key, i))
    for name in names:
        same = [row for row in rows if row["workload"] == name]
        _check(len({_encode(row["prefix"]) for row in same}) == 1, ("repeated prefix", name))
        _check(len({_encode(row["suffix"]) for row in same}) == len(same), ("distinct suffixes", name))

    for scale in (8, 32):
        larger = generate_workloads(scale=scale)
        _check(len(larger) == len(rows), ("scaled length", scale))
        for row, big in zip(rows, larger):
            name = row["workload"]
            _check(all(row[k] == big[k] for k in ("request_id", "workload", "suffix")), name)
            if name in ("tiny", "tiny_pair"):
                _check(row == big, ("fixed control", name))
            else:
                _check(len(_encode(row["prefix"])) < len(_encode(big["prefix"])), ("growth", name))

    rows[0]["prefix"][1]["components"][0]["label"] = "changed"
    _check(rows[6]["prefix"][1]["components"][0]["label"] == "worker-000", "nested aliasing")
    _check(generate_workloads(1)[0]["prefix"] == rows[6]["prefix"], "independent calls")
    for name, value, expected in (("count", -1, ValueError), ("count", True, TypeError),
                                  ("scale", 0, ValueError), ("scale", 1.5, TypeError),
                                  ("seed", None, TypeError)):
        try:
            generate_workloads(**{name: value})
        except expected:
            continue
        raise AssertionError(("invalid input accepted", name, value))
    return {"records": len(rows), "workloads": len(names), "scales": [1, 8, 32]}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
