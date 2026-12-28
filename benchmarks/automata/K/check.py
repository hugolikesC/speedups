"""Check the alarm tables and compare every correction with a full table walk."""
from collections import Counter
from hashlib import sha256
from itertools import product
from random import Random
import re

from workload import cases, special


def _walk(doc, transitions, costs):
    state = score = 0
    for b in doc:
        score += costs[state][b]
        state = transitions[state][b]
    return state, score


def _same(got, want):
    assert type(got) is tuple and len(got) == 2
    assert type(got[0]) is type(got[1]) is int and got == want, (got, want)


def _tables(transitions, costs):
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 13
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(x) is int for x in row)
    for state, b in product(range(13), range(256)):
        inside = 32 <= b <= 223
        assert transitions[state][b] == (0 if inside else min(12, state + 1))
        assert costs[state][b] == int(not inside and state == 11)


def _sample(seed):
    samples = cases(seed)
    assert type(samples) is dict and list(samples) == ["sustained-alarm"]
    sample = samples["sustained-alarm"]
    assert type(sample) is tuple
    doc, transitions, costs, edits = sample
    assert type(doc) is bytes and type(edits) is list and 56 <= len(edits) <= 104
    _tables(transitions, costs)
    engine = special(doc, transitions, costs)
    answer = engine.value()
    want = _walk(doc, transitions, costs)
    _same(answer, want)
    saved = [(answer, want)]
    digest = sha256(doc)
    total = peak = len(doc)
    windows = len(doc) + 1
    suffixes = 0
    kinds, deltas = set(), Counter()
    for edit in edits:
        assert type(edit) is tuple
        a, b, patch = edit
        assert type(a) is type(b) is int and 0 <= a <= b <= len(doc)
        assert type(patch) is bytes and len(patch) <= 256 * 1024
        assert patch != doc[a:b]
        kinds.add((a < b, bool(patch)))
        windows += b - a + len(patch) + 4 * 12
        if b - a != len(patch):
            suffixes += len(doc) - b
        doc = doc[:a] + patch + doc[b:]
        total += len(doc)
        peak = max(peak, len(doc))
        digest.update(len(doc).to_bytes(4, "big"))
        digest.update(doc)
        answer = engine.replace(a, b, patch)
        previous = want[1]
        want = _walk(doc, transitions, costs)
        deltas[want[1] - previous] += 1
        assert want[1] == len(re.findall(rb"[\x00-\x1f\xe0-\xff]{12,}", doc))
        _same(answer, want)
        _same(engine.value(), want)
        _same(engine.value(), want)
        saved.append((answer, want))

    del engine
    for got, expected in saved:
        _same(got, expected)
    assert kinds == {(True, True), (True, False), (False, True)}
    assert {-2, -1, 0, 1, 2} <= deltas.keys()
    assert 2_000_000 <= total <= 12_000_000 and peak <= 256 * 1024
    assert samples == cases(seed)
    print(f"seed {seed} | {len(edits)} edits | {total} bytes summed | {peak} peak")
    print(f"  initial {saved[0][0]} | final {saved[-1][0]}")
    print(f"  score changes {len(edits) - deltas[0]} | count ranges at most {windows} bytes")
    print(f"  suffix bytes on length changes {suffixes}")
    print("  SHA256", digest.hexdigest())
    return transitions, costs


def _joins(transitions, costs):
    # Include the two ends, both band boundaries and changes of polarity.
    pulse = b"\x00\xff\x1f\xe0" * 4
    patches = (b"", b"\xdf", b"\x1f", pulse[:11], pulse[:12], pulse[:13])
    for i, j in product(range(15), repeat=2):
        for head, tail in product((b"", b"\x20"), repeat=2):
            left, right = head + pulse[:i], pulse[:j] + tail
            a = len(left)
            for gap in (b"", b"\x20", b"\x20\xdf"):
                doc = left + gap + right
                engine = special(doc, transitions, costs)
                before = _walk(doc, transitions, costs)
                _same(engine.value(), before)
                for patch in patches:
                    want = _walk(left + patch + right, transitions, costs)
                    _same(engine.replace(a, a + len(gap), patch), want)
                    _same(engine.replace(a, a + len(patch), gap), before)


def _stress(seed, transitions, costs):
    rng = Random(seed)
    docs = [b"", bytes(range(256)) * 2]
    engines = [special(doc, transitions, costs) for doc in docs]
    saved = []
    for k in range(320):
        idx = k % 2
        doc = docs[idx]
        n = len(doc)
        a = rng.choice((0, n, rng.randrange(n + 1)))
        b = min(n, a + rng.randrange(48))
        patch = rng.choice((doc[a:b], b"", rng.randbytes(rng.randrange(90)),
                            b"\xe0\x1f" * 12, b"\xdf", b"\x00" * 11))
        if k % 53 == 0:
            a, b, patch = 0, n, b""
        if k % 53 == 1:
            a, b, patch = 0, n, rng.randbytes(256)
        docs[idx] = doc[:a] + patch + doc[b:]
        got = engines[idx].replace(a, b, patch)
        want = _walk(docs[idx], transitions, costs)
        _same(got, want)
        _same(engines[idx].value(), want)
        _same(engines[1 - idx].value(), _walk(docs[1 - idx], transitions, costs))
        saved.append((got, want))
    del engines
    for got, want in saved:
        _same(got, want)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for number in (1, 2):
        tables = _sample(number)
        _stress(number, *tables)
    _joins(*tables)
    print("OK")
