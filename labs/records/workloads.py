"""Deterministic repeated JSON records for local general-purpose benchmarks."""

from random import Random


_KINDS = ("logs", "documents", "configs", "measurements", "tiny", "tiny_pair")


def _prefix(kind, scale):
    """Construct a fresh reference table so mutations cannot leak across records."""
    rows = range(4 * scale)
    if kind == "logs":
        return [
            {"format": "event-log", "revision": 2, "fields": ["tick", "component", "level", "ms"]},
            {"components": [{"id": i, "label": f"worker-{i:03d}", "pool": i % 4} for i in rows]},
        ]
    if kind == "documents":
        return [
            {"collection": "Field notes", "language": "en", "edition": 3},
            {"sections": [{"key": f"S{i:03d}", "heading": f"Observation site {i + 1}",
                           "tags": ["survey", "east" if i % 2 else "west"]} for i in rows]},
        ]
    if kind == "configs":
        return [
            {"defaults": {"workers": 4, "enabled": True, "priority": "normal"}},
            {"profiles": {f"batch-{i}": {"workers": 2 + i % 7, "retry_limit": i % 3}
                          for i in rows}},
            {"checks": ["validate", "prepare", "summarize"]},
        ]
    if kind == "measurements":
        return [{"units": "°C", "sensors": [{"id": i, "zone": i % 8, "offset": (i % 5) / 10}
                                           for i in rows]}]
    if kind == "tiny":
        return [{"v": 1}]
    return [{"x": 0}, {"y": 1}]


def _suffix(kind, turn, rng):
    # Holding these rows fixed across scales isolates changes in reference size.
    if kind == "logs":
        return [{"tick": 10 * turn + i, "component": rng.randrange(4),
                 "level": rng.choice(("info", "warn", "error")), "ms": rng.randrange(1, 500)}
                for i in range(1 + turn % 3)]
    if kind == "documents":
        title = rng.choice(("Café garden", "North ridge", "Creek bend", "Lake shore"))
        return [{"section": f"S{rng.randrange(4):03d}", "revision": turn + 1,
                 "text": f'{title}\nSurvey {turn + 1} recorded as "complete".'}]
    if kind == "configs":
        return [{"revision": turn + 1, "profile": f"batch-{rng.randrange(4)}"},
                {"overrides": {"enabled": turn % 2 == 0, "priority": rng.choice(("low", "high"))}}]
    if kind == "measurements":
        return [{"sample": turn, "sensor": rng.randrange(4),
                 "values": [rng.randrange(100, 250) / 10 for _ in range(3 + turn % 4)]}]
    if kind == "tiny":
        return [{"i": turn}]
    return [{"n": turn}, {"odd": bool(turn % 2)}]


def generate_workloads(count=24, seed=17, scale=1):
    """Return exactly count ordinary JSON records in a fixed interleaved order.

    Each workload repeats its prefix and has a changing suffix. Positive integer
    scale grows only the four reference tables. Both tiny controls stay fixed.
    Integer seed drives a local random stream and leaves global state untouched.
    """
    for name, value, minimum in (("count", count, 0), ("seed", seed, None), ("scale", scale, 1)):
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
        if minimum is not None and value < minimum:
            raise ValueError(f"{name} must be at least {minimum}")

    rng = Random(seed)
    records = []
    for index in range(count):
        turn, slot = divmod(index, len(_KINDS))
        kind = _KINDS[slot]
        records.append({"workload": kind, "request_id": f"sample-{index:06d}",
                        "prefix": _prefix(kind, scale), "suffix": _suffix(kind, turn, rng)})
    return records
