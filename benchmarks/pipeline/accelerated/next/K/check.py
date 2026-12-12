"""Full-wire verification for both fixed-field refrigeration protocols."""
from hashlib import sha256
from itertools import product
import json

from stream import cases


def _literal(labels, readings):
    rows = sorted(zip(labels, readings))
    text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def _compare(make, names, frames):
    # A second writer gets the same labels in a different input order and
    # interleaves its own snapshots, starting at the other end of the stream.
    first = make(names)
    second = make(names[1:] + names[:1])
    expected = [_literal(names, row) for row in frames]
    held = []
    for i, row in enumerate(frames):
        other = frames[-1 - i]
        a = first.encode(row)
        b = second.encode(other[1:] + other[:1])
        assert type(a) is bytes and a == expected[i], i
        assert type(b) is bytes and b == expected[-1 - i], i
        held.append(a)
    assert held == expected
    replay = make(names)
    for row, answer in zip(frames, held):
        repeated = replay.encode(tuple(list(row)))
        assert type(repeated) is bytes and repeated == answer
    return held


def _patterns(make, alphabet):
    # The scalar and the explicit surrogate pair have equal JSON spellings.
    twin_labels = tuple(sorted(("\U00010000", "\ud800\udc00", "\U00010001", "\ud800\udc01")))
    uniform = tuple(f"sensor/{i:02d}" for i in range(17))
    irregular = ("", "B", "B/10", "B/2", "\t", '"\\', "%s", "\x00\x1f\x7f",
                 "°C", "\ud800", "\udfff", "🚚" * 2048)
    _compare(make, twin_labels, list(product(alphabet, repeat=4)))
    for names in (uniform, tuple(sorted(irregular)), irregular):
        n = len(names)
        rows = [(v,) * n for v in alphabet]
        base = tuple(alphabet[i % len(alphabet)] for i in range(n))
        rows.extend([base, tuple(list(base))])
        for i in range(n):
            # Change just one cell, including the first and last, then undo.
            replacement = (alphabet[(i + 1) % len(alphabet)],)
            rows.extend([base[:i] + replacement + base[i + 1:], base])
        _compare(make, names, rows)


def _check(seed, name, sample):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, make = sample
    n = len(names)
    assert type(names) is tuple and 4 <= n == len(set(names)) <= 800
    assert all(type(k) is str and len(k) <= 2048 for k in names)
    assert tuple(sorted(names)) == names and len({len(k) for k in names}) == 1
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1000 <= n * len(frames) <= 30000 and callable(make)
    pulses = name == "fan-pulses"
    for row in frames:
        assert type(row) is tuple and len(row) == n
        if pulses:
            assert all(type(v) is int and 0 <= v <= 9 for v in row)
        else:
            assert all(type(v) is str and len(v) == 1 and v in "CIDRF" for v in row)

    replies = _compare(make, names, frames)
    size = sum(map(len, replies))
    assert size < 4 * 1024**2
    changes = [sum(x != y for x, y in zip(a, b)) for a, b in zip(frames, frames[1:])]
    if pulses:
        assert sum(changes) > n * len(changes) // 3
    else:
        assert min(changes) == 0 < max(changes)
    h = sha256()
    for packet in replies:
        h.update(packet)
    print(f"{name} seed {seed} | {n} fields x {len(frames)} | {size} bytes"
          f" | {sum(changes)}/{n * len(changes)} changes | {changes.count(0)} repeats")
    print(f"  SHA256 {h.hexdigest()}")


def main():
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and set(batch) == {"fan-pulses", "zone-modes"}
        for name, sample in batch.items():
            _check(seed, name, sample)
        assert batch == cases(seed)
    _patterns(batch["fan-pulses"][2], tuple(range(10)))
    _patterns(batch["zone-modes"][2], tuple("CIDRF"))
    print("OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
