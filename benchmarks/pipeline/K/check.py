"""Replay every edit through a full graph evaluation and a direct rebuild."""
import json
from hashlib import sha256

from app import case, direct


def _numeric(value):
    return type(value) is int and -10**18 <= value <= 10**18


def _structure(initial, nodes, targets, names, frames):
    m = len(initial)
    assert type(initial) is tuple and 30 <= m <= 1200 and all(map(_numeric, initial))
    assert type(nodes) is tuple and 150 <= len(nodes) <= 2600
    assert type(frames) is list and 70 <= len(frames) <= 160 and frames[0] == {}
    assert 20_000 <= len(nodes) * len(frames) <= 160_000
    assert type(targets) is tuple and type(names) is tuple
    assert 32 <= len(targets) == len(names) == len(set(names)) <= 180
    assert all(type(n) is str for n in names)
    assert all(type(t) is int and 0 <= t < m + len(nodes) for t in targets)
    needed = set(targets)
    for j in reversed(range(len(nodes))):
        assert type(nodes[j]) is tuple and m + j in needed
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        needed.update(parents)
    assert len(needed) == m + len(nodes)


def _full(inputs, nodes, targets):
    values = list(inputs)
    for fn, parents in nodes:
        value = fn(*(values[p] for p in parents))
        assert _numeric(value)
        values.append(value)
    return tuple(values[t] for t in targets)


def _wire(names, outputs):
    rows = sorted(zip(names, outputs))
    body = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (body + "\n").encode("ascii")


def _stream(seed):
    initial, nodes, targets, names, frames = case(seed)
    _structure(initial, nodes, targets, names, frames)
    build = direct(initial, names)
    inputs = list(initial)
    digest = sha256()
    earlier = None
    absorbed = widest = quiet = 0
    retained = []
    for step, edits in enumerate(frames):
        assert type(edits) is dict and len(edits) <= 2
        assert all(type(i) is int and 0 <= i < len(inputs) and _numeric(v)
                   for i, v in edits.items())
        effective = any(inputs[i] != v for i, v in edits.items())
        for i, v in edits.items():
            inputs[i] = v
        outputs = _full(inputs, nodes, targets)
        expected = _wire(names, outputs)
        patch = edits.copy()
        actual = build.apply(patch)
        assert patch == edits
        patch.clear()
        assert type(actual) is bytes and actual == expected, (seed, step)
        retained.append((actual, expected))
        digest.update(actual)
        if earlier is not None:
            quiet += not effective
            absorbed += effective and outputs == earlier
            changes = sum(a != b for n, a, b in zip(names, earlier, outputs)
                          if n.endswith("/ready"))
            widest = max(widest, changes)
        earlier = outputs
    assert all(a == b for a, b in retained)
    assert (initial, nodes, targets, names, frames) == case(seed)
    assert quiet and absorbed and widest > 1
    print(f"seed {seed} | {len(frames)} frames | {quiet} unchanged inputs after initial"
          f" | {absorbed} edits absorbed | max {widest} changed ready times")
    print(f"  SHA256 of concatenated JSON lines {digest.hexdigest()}")


def _crossings():
    # Fix the first four bookings in seed 1 to exercise both queues and setup.
    initial, nodes, targets, names, _ = case(1)
    build = direct(initial, names)
    inputs = list(initial)

    def board(patch):
        for i, v in patch.items():
            inputs[i] = v
        actual = build.apply(patch)
        assert actual == _wire(names, _full(inputs, nodes, targets))
        return dict(json.loads(actual))

    def times(rows):
        return [rows[f"order/{i:03d}/ready"] for i in range(1, 5)]

    patch = [10] + [0] * 10  # first printer opens at minute 10
    patch.extend([12, 0, 7, 37, 12, 0, 0, 42, 12, 0, 0, 43, 60, 0, 0, 90])
    start = board(dict(enumerate(patch)))
    # Finish printing at 17, 7, 7, 40. Finish rolling at 29, 19, 35, 62.
    assert times(start) == [37, 45, 43, 90]
    assert start["order/001/late"] == 0 and start["order/002/late"] == 3
    assert board({13: 10}) == start  # waiting for the printer
    assert board({11: 11}) == start  # still four sheets and two cartons
    delayed = board({13: 11})
    assert times(delayed) == [38, 46, 44, 91] and delayed["order/001/late"] == 1
    # Gloss adds drying time and forces a stock change on both orders 1 and 4.
    gloss = board({13: 7, 12: 1})
    assert times(gloss) == [46, 54, 52, 100]
    extension = board({14: 48})
    gloss["order/001/late"] = 0
    gloss["shift/late-orders"] -= 1
    gloss["shift/late-minutes"] -= 9
    assert extension == gloss

    # Clear the queues before the final approval. A matte run takes 27 minutes.
    small = {}
    for base in range(11, len(inputs), 4):
        small.update({base: 12, base + 1: 0, base + 2: 0})
    last_proof = len(inputs) - 2
    small[last_proof] = 453
    on_time = board(small)
    assert on_time["shift/finish"] == 480 and on_time["shift/overtime"] == 0
    assert board({last_proof: 454})["shift/overtime"] == 1
    assert board({last_proof: 452})["shift/overtime"] == 0


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for example in (1, 2):
        _stream(example)
    _crossings()
    print("OK")
