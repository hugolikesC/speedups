"""Check the four forward streams on seeds 1 and 2 against independent calculations."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(ok, note):
    if not ok:
        raise AssertionError(note)


def same(got, expected, where):
    require(type(got) is tuple and len(got) == len(expected)
            and all(type(x) is type(y) and x == y for x, y in zip(got, expected)), where)


# Direct application references only read the current inputs and layout constants.
# They do not invoke compute, special or any cache.
def catalogue(m, values, q):
    field, slot = divmod(q, m.SLOTS)
    edition, item = divmod(slot, m.ITEMS)
    path = []
    while edition >= 0:
        path.append(edition * m.ITEMS + item)
        edition = m.PARENT[edition]
    title = detail = None
    for location in reversed(path):
        if values[location] is not None:
            title = values[location]
        if values[location + m.SLOTS] is not None:
            detail = values[location + m.SLOTS]
    if field < 2:
        return (title, detail)[field]
    if not title or values[q] == 0:
        return None
    return " · ".join((title, detail)) if values[q] == 2 and detail else title


def availability(m, values, q):
    room, node = divmod(q, m.NODES)
    lo, hi = 0, m.SLOTS
    for direction in bin(m.NODES - node)[3:]:
        mid = (hi + lo) // 2
        if direction == "0":
            hi = mid
        else:
            lo = mid
    for slot in range(lo, hi):
        if values[room * m.SLOTS + slot] == b"F":
            return slot
    return None


def smoothed(m, values, q):
    station = q // m.STEPS
    gain = 4 - values[m.SAMPLES + station]
    start = q
    while start > station * m.STEPS and values[start - 1] is not None:
        start -= 1
    level = values[start]
    for j in range(start + 1, q + 1):
        if values[j] is None:
            return None
        level += (gain * (values[j] - level) + 2) // 4
    return level


def terminal(m, values, q):
    row, ready = divmod(q, m.SLOTS)
    stop, route = divmod(row, m.LINES)
    stack = [(stop + 1, ready)]
    arrivals = []
    while stack:
        remaining, departure = stack.pop()
        for jump in range(1, min(remaining, 2) + 1):
            level = remaining - jump + (m.LEGS if jump == 2 else 0)
            index = (m.LINES * level + route) * m.SLOTS + departure
            arrival = values[index]
            if arrival is None:
                continue
            if jump == remaining:
                arrivals.append(arrival)
            elif arrival < m.SLOTS:
                stack.append((remaining - jump, arrival))
    return min(arrivals, default=None)


def coverage(m, values, count, compute, engine, direct):
    def query(q):
        return compute(q, values.__getitem__, query)

    for start in range(0, count, 211):
        ids = tuple(range(start, min(start + 211, count)))
        expected = tuple(direct(m, values, q) for q in ids)
        same(tuple(map(query, ids)), expected, "all-question callback")
        same(engine.apply({}, ids), expected, "all-question specialist")


def check(m, seed, direct, validate):
    samples = m.cases(seed)
    require(type(samples) is dict and len(samples) == 1, "single case")
    label, sample = next(iter(samples.items()))
    require(type(label) is str and re.fullmatch("[a-z]+", label), "case label")
    answers = validate(sample)
    initial, count, compute, frames = sample
    require(len(answers) == len(frames), "answer frame count")
    values = list(initial)
    engine = m.special(initial, count, compute)
    split = m.special(initial, count, compute)
    coverage(m, values, count, compute, split, direct)
    retained = []
    for i, ((edits, requests), answer) in enumerate(zip(frames, answers)):
        for j, value in edits.items():
            values[j] = value
        expected = tuple(direct(m, values, q) for q in requests)
        same(answer, expected, "validator")
        reply = engine.apply(edits, requests)
        same(reply, expected, "ordinary specialist")
        retained.append(reply)
        same(split.apply(edits, ()), (), "edits without requests")
        if i % 13 == 5:
            require(split.clear() is None, "clear")
        extra = requests[::-1] + requests[:2]
        same(split.apply({}, extra), expected[::-1] + expected[:2], "split, reordered, duplicated")
    coverage(m, values, count, compute, engine, direct)
    engine.clear()
    coverage(m, values, count, compute, engine, direct)
    for got, expected in zip(retained, answers):
        same(got, expected, "retained answer")
    repeated = m.cases(seed)[label]
    require((initial, count, frames) == (repeated[0], repeated[1], repeated[3]),
            "determinism or mutation")
    return sha256(ascii((label, initial, count, frames, answers)).encode("ascii")).hexdigest()


def run(validator):
    validate = load("forward_validate", validator).validate
    fingerprints = []
    for name, direct in zip(("one", "two", "three", "four"),
                            (catalogue, availability, smoothed, terminal)):
        module = load("forward_" + name, HERE / (name + ".py"))
        first, second = (check(module, seed, direct, validate) for seed in (1, 2))
        require(first != second, "seeds must differ")
        fingerprints.extend((first, second))
    return sha256("".join(fingerprints).encode("ascii")).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validator", type=Path, default=HERE.parent / "F" / "validate.py")
    args = parser.parse_args()
    print("OK", run(args.validator))
