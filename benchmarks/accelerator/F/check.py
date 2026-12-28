"""Validate generated contact sheets and compare all position tuples."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re

spec = spec_from_file_location("workload", Path(__file__).with_name("workload.py"))
workload = module_from_spec(spec)
spec.loader.exec_module(workload)


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def integer(value):
    return type(value) is int and abs(value) < 1 << 63


def pair(value):
    return type(value) is tuple and len(value) == 2


def settings(pairs):
    require(type(pairs) is tuple and len(pairs) <= 128, "settings tuple")
    keys = set()
    for entry in pairs:
        require(pair(entry), "setting pair")
        name, value = entry
        require(type(name) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", name), "field name")
        require(name not in keys and integer(value), "duplicate or noninteger setting")
        require(1 <= value <= 5 if name == "min_stars" else -1 <= value <= 1, "mode")
        keys.add(name)
    return keys


def advance_reserve(values, changed, kept, cutoff, count):
    """Update ordered leaders given the current values and changed positions."""
    pool = {}
    candidates = []
    if cutoff is not None:
        pool = {p: key for p, key in kept.items() if p < len(values)}
        for p in changed:
            pool[p] = (values[p], -p)
        candidates = [key for key in pool.values() if key >= cutoff]
    rebuild = len(candidates) < count
    if rebuild:
        candidates = [(value, -p) for p, value in enumerate(values)]
    candidates.sort(reverse=True)
    limit = 2 * count
    if rebuild or len(candidates) > limit:
        candidates = candidates[:limit]
        cutoff = candidates[-1]
    kept = {-key[1]: key for key in candidates}
    inspected = len(pool) + (len(values) if rebuild else 0)
    return kept, cutoff, rebuild, inspected


def reference(payload):
    require(pair(payload), "payload")
    initial, frames = payload
    keys = settings(initial)
    require(keys == {"min_stars", *workload.TAGS} and len(keys) == 21, "schema")
    require(type(frames) is tuple and 8 <= len(frames) <= 48, "frames")
    state = dict(initial)
    count = workload.k()
    require(integer(count) and 1 <= count <= 256, "shortlist size")
    answers = []
    previous, kept, cutoff = (), {}, None
    total = rebuilds = inspected = 0
    for frame in frames:
        require(pair(frame), "frame")
        changes, items = frame
        require(settings(changes) <= keys, "unknown field")
        state.update(changes)
        require(type(items) is tuple and max(8, count) <= len(items) <= 2048, "sheet size")
        total += len(items)
        values = []
        for item in items:
            require(integer(item) and item >= 0 and ((item >> 20) & 127) < 100, "metadata")
            raw = workload.score(item, state.__getitem__)
            require(integer(raw) and -1 <= raw < 200, "score")
            value = workload.post(raw)
            require(integer(value) and 0 <= value <= 10, "priority")
            values.append(value)
        ranked = sorted(range(len(items)), key=lambda p: (-values[p], p))
        answer = tuple(ranked[:count])
        answers.append(answer)
        changed = (p for p, value in enumerate(values)
                   if p >= len(previous) or value != previous[p])
        kept, cutoff, rebuild, work = advance_reserve(values, changed, kept, cutoff, count)
        require(tuple(kept)[:count] == answer, "reserve check")
        require(count <= len(kept) <= 2 * count, "reserve bound")
        require(all((v, -p) < cutoff for p, v in enumerate(values) if p not in kept),
                "omitted key above cutoff")
        previous = values
        rebuilds += int(rebuild)
        inspected += work
    require(1024 <= total <= 24000, "item budget")
    return tuple(answers), rebuilds, inspected


def check(name, payload, known=None):
    before = repr(payload)
    require(len(before.encode("ascii")) <= 1 << 20, "payload bytes")
    expected, rebuilds, inspected = reference(payload)
    if known is not None:
        require(expected == known, "hand calculation")
    got = workload.special(payload)
    require(type(got) is tuple and len(got) == len(expected), "answer collection")
    for i, (answer, want) in enumerate(zip(got, expected)):
        require(type(answer) is tuple and all(integer(p) for p in answer), "position types")
        require(answer == want, (name, i, answer, want))
    require(len(repr(got).encode("ascii")) <= 1 << 20, "answer bytes")
    require(repr(payload) == before, "input mutation")
    frames = payload[1]
    total = sum(len(items) for _, items in frames)
    builds = 1 + sum(frames[i][1] != frames[i - 1][1] for i in range(1, len(frames)))
    print(name, "frames", len(frames), "positions", total, "layouts built", builds,
          "reserve rebuilds", rebuilds, "candidate keys", inspected)
    return got, expected


def hand_case():
    # Ten meaningful slots and low-grade padding. Positions 1 and 6 repeat.
    def photo(serial, quality, tags=0):
        return (serial << 27) | (quality << 20) | tags

    coast, fog = 1, 1 << 10
    head = (photo(0, 80), photo(1, 20, coast), photo(2, 99, coast | fog),
            photo(3, 80, coast), photo((1 << 36) - 1, 99), photo(5, 99, coast),
            photo(1, 20, coast), photo(7, 19), photo(8, 59), photo(9, 62, coast))
    tail = tuple(photo(i, 0) for i in range(10, 128))
    sheet = head + tail
    rotated = head[-1:] + head[:-1] + tail
    initial = (("min_stars", 1),) + tuple((name, 0) for name in workload.TAGS)
    frames = (
        ((("min_stars", 2), ("coast", 1), ("fog", -1)), sheet),
        ((("coast", 0),), sheet),
        ((("min_stars", 5),), sheet),
        ((("coast", -1),), sheet),
        ((("min_stars", 2), ("coast", 1), ("fog", 0)), sheet),
        ((("fog", -1),), rotated),
        ((("coast", -1), ("fog", 1)), rotated),
        ((), (head[2],) * 128),
    )
    known = (
        (3, 5, 9, 1, 6, 0, 4, 8),
        (0, 3, 4, 5, 9, 8, 1, 6),
        (0, 3, 4, 5, 1, 2, 6, 7),
        (0, 4, 1, 2, 3, 5, 6, 7),
        (2, 3, 5, 9, 1, 6, 0, 4),
        (4, 6, 0, 2, 7, 1, 5, 9),
        (1, 5, 9, 0, 2, 3, 4, 6),
        (0, 1, 2, 3, 4, 5, 6, 7),
    )
    return check("hand", (initial, frames), known)


def main():
    label = workload.label()
    require(type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", label), "label")
    saved = [hand_case()]
    first = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and tuple(cases) == ("ordinary", "adverse"), "case order")
        require(cases == workload.cases(seed), "determinism")
        for name, payload in cases.items():
            if first is not None:
                require(first[name] != payload, "seed variation")
            saved.append(check(f"{name} {seed}", payload))
        first = cases
    require(all(got == want for got, want in saved), "saved results")
    print("ok")


if __name__ == "__main__":
    main()
