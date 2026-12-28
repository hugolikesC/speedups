"""Validate the grammar, then compare every update to a fresh table walk."""

from collections import Counter
from itertools import product
import random

from workload import cases, special


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def walk(doc, transitions, costs):
    state = score = 0
    for byte in doc:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def classify(field):
    """Independent field grammar using only splits and ASCII digit tests."""
    if not field:
        return 0
    if field[:1] in (b"+", b"-"):
        field = field[1:]
        if not field:
            return 1
    whole, dot, fraction = field.partition(b".")
    if not whole.isdigit():
        return 5
    if not dot:
        return 2
    if not fraction:
        return 3
    return 4 if fraction.isdigit() else 5


def by_fields(doc):
    parts = doc.split(b"\n")
    tail = classify(parts.pop())
    errors = sum(classify(p) not in (2, 4) for p in parts)
    return tail, errors + (tail == 5)


def expect(reply, wanted):
    require(type(reply) is tuple and len(reply) == 2, "answer shape")
    require(all(type(x) is int for x in reply), "answer types")
    require(reply == wanted, (reply, wanted))


def check_tables(transitions, costs):
    for table, low, high in ((transitions, 0, 5), (costs, -(1 << 31), (1 << 31) - 1)):
        require(type(table) is tuple and len(table) == 6, "table shape")
        for row in table:
            require(type(row) is tuple and len(row) == 256, "row shape")
            require(all(type(x) is int and low <= x <= high for x in row), "table entry")
    for state, prefix in enumerate((b"", b"-", b"9", b"+1.", b"-9.0", b"\xff")):
        require(walk(prefix, transitions, costs)[0] == state, "state witness")
        for byte in range(256):
            doc = prefix + bytes([byte])
            expected = by_fields(doc)
            expect(walk(doc, transitions, costs), expected)
            expect(special(doc, transitions, costs).value(), expected)


def replay(doc, transitions, costs, edits, *, generated=False):
    engine = special(doc, transitions, costs)
    saved, sizes = [], []
    kinds = Counter()
    moved = 0
    cut_at, deleted = None, b""
    reply = engine.value()
    for edit in [None] + edits:
        if edit is not None:
            require(type(edit) is tuple and len(edit) == 3, "edit shape")
            a, b, patch = edit
            require(type(a) is type(b) is int and 0 <= a <= b <= len(doc), "offsets")
            require(type(patch) is bytes and len(patch) <= 256 * 1024, "patch")
            if generated:
                require(doc[a:b] != patch, "unchanged edit")
                kind = "insert" if a == b else ("replace" if patch else "delete")
                kinds[kind] += 1
                if a == b and patch == deleted and patch.count(b"\n") >= 24:
                    require(a != cut_at and patch.endswith(b"\n"), "relocated rows")
                    moved += 1
                cut_at, deleted = (a, doc[a:b]) if not patch else (None, b"")
            doc = doc[:a] + patch + doc[b:]
            reply = engine.replace(a, b, patch)
        expected = walk(doc, transitions, costs)
        expect(reply, expected)
        expect(engine.value(), expected)
        expect(engine.value(), expected)
        saved.append((reply, expected))
        sizes.append(len(doc))
    del engine
    for reply, expected in saved:
        expect(reply, expected)
    if generated:
        require(kinds == {"insert": 36, "delete": 20, "replace": 36}, "edits")
        require(moved == 8, "batch moves")
        require(max(sizes) <= 256 * 1024, "version size")
        require(2_000_000 <= sum(sizes) <= 12_000_000, "sum of version sizes")
        require({reply[0] for reply, _ in saved} == set(range(6)), "final states")
        require(Counter(x[1] for x, _ in saved) == {0: 61, 1: 24, 2: 8}, "damage")
        return sum(sizes), max(sizes)


def check_generated(seed):
    before = random.getstate()
    samples = cases(seed)
    require(type(samples) is dict and list(samples) == ["decimal-readings"], "name")
    require(cases(seed) == samples and before == random.getstate(), "randomness")
    sample = samples["decimal-readings"]
    require(type(sample) is tuple and len(sample) == 4, "sample")
    doc, transitions, costs, edits = sample
    require(type(doc) is bytes and type(edits) is list and len(edits) == 92, "stream")
    check_tables(transitions, costs)
    total, peak = replay(*sample, generated=True)
    largest = max(len(data) for _, _, data in edits)
    print(f"seed {seed}  {total} version bytes  {peak} peak  {largest} largest patch")
    return sample


def check_cuts(tables):
    alphabet = b"0+-.\n\xff"
    patches = [b"", b"\n\n", b"1.0\n"] + [bytes([x]) for x in alphabet]
    for size in range(4):
        for symbols in product(alphabet, repeat=size):
            doc = bytes(symbols)
            for a in range(size + 1):
                for b in range(a, size + 1):
                    for patch in patches:
                        engine = special(doc, *tables)
                        changed = doc[:a] + patch + doc[b:]
                        want = walk(changed, *tables)
                        expect(want, by_fields(changed))
                        expect(engine.replace(a, b, patch), want)
                        restored = engine.replace(a, a + len(patch), doc[a:b])
                        expect(restored, by_fields(doc))

    n = 65536
    replay(b"9" * n, *tables, [
        (n, n, b"."),
        (n + 1, n + 1, b"\n-"),
        (1, n, b"\xff"),
        (0, 5, b"\n" * n),
        (1, n - 1, b""),
        (0, 2, b""),
        (0, 0, b""),
    ])


def check_interleaved(seed, tables):
    rng = random.Random(seed)
    docs = [b"", b"-\n+.0\n3.1", bytes(range(256))]
    engines = [special(doc, *tables) for doc in docs]
    for turn in range(1200):
        i = rng.randrange(len(docs))
        n = len(docs[i])
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        patch = bytes(rng.choice(b"0123+-. \n\n\x80") for _ in range(rng.randrange(24)))
        if turn % 17 == 0:
            a, b, patch = 0, n, rng.randbytes(rng.randrange(512))
        elif turn % 5 == 0:
            b = a
        elif turn % 7 == 0:
            patch = b""
        docs[i] = docs[i][:a] + patch + docs[i][b:]
        expect(engines[i].replace(a, b, patch), walk(docs[i], *tables))
        for engine, doc in zip(engines, docs):
            expect(engine.value(), by_fields(doc))


def main():
    first = check_generated(1)
    second = check_generated(2)
    require(first[0] != second[0] and first[3] != second[3], "seed variation")
    require(first[1:3] == second[1:3], "fixed grammar")
    tables = first[1:3]
    check_cuts(tables)
    for seed in (1, 2):
        check_interleaved(seed, tables)
    print("decimal-readings checks passed")


if __name__ == "__main__":
    main()
