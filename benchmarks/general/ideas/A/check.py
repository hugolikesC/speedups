"""Small implication checks and differential runs with short edit streams."""

from functools import partial
from itertools import product
from pathlib import Path
from random import Random
import sys


def substitutions(rows, replacements, compute, check, exact=False):
    saved = compute(rows)
    counts = [0, 0, 0]
    for i, old in enumerate(rows):
        for new in replacements(i):
            after = compute(rows[:i] + (new,) + rows[i + 1:])
            accept = check(saved, i, old, new)
            assert not accept or saved == after
            if exact:
                assert accept == (saved == after)
            counts[0] += 1
            counts[1] += int(accept)
            counts[2] += int(not accept and saved == after)
    return counts


def implications(m):
    total = accepted = conservative = 0

    def add(counts):
        nonlocal total, accepted, conservative
        n, a, c = counts
        total, accepted, conservative = total + n, accepted + a, conservative + c

    lines = (b"x", b" x #a", b"\t", b"#", b"y")
    for rows in product(lines, repeat=3):
        add(substitutions(rows, lambda i: lines, m.preview, m.same_line, True))

    points = ((0, 0), (1, 0), (0, -1), (2, 0))
    for rows in product(points, repeat=4):
        for k in (0, 1, 3):
            build = partial(m.nearest, k=k)
            add(substitutions(rows, lambda i: points, build, m.same_neighbors, True))

    arcs = ((0, 1), (0, 2), (1, 2), (1, 3), (2, 3))
    for weights in product(range(3), repeat=5):
        rows = tuple(edge + (d,) for edge, d in zip(arcs, weights))
        a, b, c, d, e = weights
        middle = max(b, a + c)
        build = partial(m.readiness, vertices=4)
        assert build(rows) == (0, a, middle, max(a + d, middle + e))
        add(substitutions(rows, lambda i: (arcs[i] + (w,) for w in range(3)),
                          build, m.same_times))
    assert conservative > 0
    print("PASS", total, "substitutions,", accepted, "accepted,", conservative,
          "conservative rejections")


def streams(m):
    rng = Random(134)
    count = 0
    for name, source, batches, compute, proof in m.examples():
        direct = m.replay(source, batches, compute, None)
        result = m.replay(source, batches, compute, proof)
        assert direct[:2] == result[:2]
        if name in ("one-call", "dense"):
            assert result[2].probes == 0
        elif name == "late-miss":
            assert result[2].probes == 8 and result[2].builds == 2
        elif name == "nearest":
            assert direct[0][-1][-1] == (25, 0)  # Smaller ID wins an equal distance.
        elif name == "uneven":
            assert result[2].normalized_bytes > direct[2].normalized_bytes
        if name not in ("preview", "nearest", "readiness"):
            continue

        for _ in range(24):
            rows, expected = list(source), list(source)
            answer = compute(rows)
            saved = [(answer, compute(expected))]
            for j in range(3):
                patch = []
                for _ in range(rng.choice((0, 1, 2, 3, 7, len(rows) // 8 + 1))):
                    i = rng.choice((0, 1, rng.randrange(len(rows))))
                    if name == "preview":
                        new = rng.choice((expected[i] + b"#", rng.randbytes(14)))
                    elif name == "nearest":
                        new = rng.randrange(-6, 7), rng.randrange(-6, 7)
                    else:
                        u, v, lag = expected[i]
                        new = u, v, rng.randrange(1 + v * 14)
                    expected[i] = new
                    patch.append((i, new))
                answer = m.revise(rows, answer, patch, compute, proof)
                saved.append((answer, compute(expected)))
                assert rows == expected and saved[-1][0] == saved[-1][1]
                count += 1
            assert all(x == y for x, y in saved)
    print("PASS", count, "updates in four-call scripts and all demonstration outputs")


def sparse_access(m):
    class Slots(list):
        def __getitem__(self, i):
            reads.append(i)
            return super().__getitem__(i)

        def __iter__(self):
            raise AssertionError("read unchanged inputs")

    def unexpected(*args):
        raise AssertionError("unexpected rebuild or probe")

    reads = []
    before = [b"line"] * 32
    answer = m.preview(before)
    rows = Slots(before)
    patch = [(30, b" line"), (2, b"line #a"), (2, b"line #b")]
    assert m.revise(rows, answer, patch, unexpected, m.same_line) == answer
    assert reads == [30, 2, 2]
    assert m.revise(rows, answer, [], unexpected, unexpected) == answer
    # A rejection must apply all remaining edits and stop checking.
    rows = list(before)
    inspected = []

    def reject(answer, i, old, new):
        inspected.append(i)
        return False

    edits = [(4, b"y"), (4, b"x"), (5, b"z")]
    assert m.revise(rows, answer, edits, m.preview, reject) == m.preview(rows)
    assert inspected == [4] and rows[4:6] == [b"x", b"z"]
    print("PASS  sparse reads, repeated writes and early rejection")


def tied_edges(m):
    # Each decrease in isolation preserves 10. Both together force 9.
    rows = [(0, 1, 10)] * 2 + [(0, 1, 1)] * 14
    build = partial(m.readiness, vertices=2)
    old = build(rows)
    edits = [(0, (0, 1, 9)), (1, (0, 1, 9))]
    for i, new in edits:
        assert build(rows[:i] + [new] + rows[i + 1:]) == old
        assert not m.same_times(old, i, rows[i], new)
    # Same old answer, first row and proposed write, but only one tight edge.
    unique = rows[:1] + [(0, 1, 1)] * 15
    assert build(unique) == old
    assert build([edits[0][1]] + unique[1:]) == (0, 9)
    assert m.revise(rows, old, edits, build, m.same_times) == (0, 9)
    print("PASS  simultaneous changes to tied constraints")


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import experiment
    implications(experiment)
    streams(experiment)
    sparse_access(experiment)
    tied_edges(experiment)


if __name__ == "__main__":
    main()
