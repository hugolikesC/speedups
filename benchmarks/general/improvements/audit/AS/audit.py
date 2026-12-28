"""Independent checks for fixed-index editable byte views."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def project(kind, mode, row):
    if kind == "levels":
        result = row[0]
        for value in row:
            if (mode == 0 and value < result) or (mode == 1 and value > result):
                result = value
        return result
    if kind == "copy":
        in_word = False
        count = 0
        for c in row:
            if c != 32 and (mode or not in_word):
                count += 1
            in_word = c != 32
        return count
    if kind == "bitmap":
        digits = format(row, "b")
        return (len(digits) if row else 0) if mode else digits.count("1")
    raise ValueError(kind)


def reference(job):
    kind, initial, requests = job
    rows = list(initial)
    answers = []
    for mode, edits, lo, hi in requests:
        assert mode in (0, 1) and 0 <= lo <= hi <= len(rows)
        for start, patch in edits:
            assert 0 <= start <= start + len(patch) <= len(rows)
            for offset, value in enumerate(patch):
                rows[start + offset] = value
        answers.append(bytes(project(kind, mode, rows[i]) for i in range(lo, hi)))
    return tuple(answers)


def lazy_levels(job):
    """A cost control for ragged inputs. Only reduce requested, stale cells."""
    kind, initial, requests = job
    assert kind == "levels"
    rows = list(initial)
    banks = {}, {}
    answers = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            for i, value in enumerate(patch, start):
                rows[i] = value
                banks[0].pop(i, None)
                banks[1].pop(i, None)
        bank = banks[mode]
        reduce_row = max if mode else min
        reply = bytearray()
        for i in range(lo, hi):
            if i not in bank:
                bank[i] = reduce_row(rows[i])
            reply.append(bank[i])
        answers.append(bytes(reply))
    return tuple(answers)


def compare(name, method, expected, actual):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((name, method, "outer type or reply count"))
    for index, (wanted, got) in enumerate(zip(expected, actual)):
        if type(got) is not bytes or wanted != got:
            raise AssertionError((name, method, index, wanted, got))


def small(kind, pair):
    # Every two-record source and ordered pair of nonempty overwrites.
    patches = tuple((pos, (row,)) for pos in (0, 1) for row in pair)
    patches += tuple((0, values) for values in product(pair, repeat=2))
    for initial in product(pair, repeat=2):
        for a, b in product(patches, repeat=2):
            for mode in (0, 1):
                yield kind, initial, (
                    (mode, (), 0, 2),
                    (1 - mode, (a, b), 2, 2),
                    (mode, (), 0, 1),
                    (1 - mode, (), 0, 2),
                    (mode, (b, a, (2, ())), 1, 2),
                    (1 - mode, (), 0, 2),
                )


def boundaries(kind, palette, pending):
    # First projection covers [32,96). Touch both ends, then move away.
    def values(start, width):
        return tuple(palette[(start + j) % len(palette)] for j in range(width))

    n = 257
    initial = values(0, n)
    writes = ((31, values(1, 3)), (94, values(3, 4)), (96, values(2, 1)),
              (208, values(4, 9)), (205, values(2, 8)), (32, values(5, 1)),
              (95, values(2, 1)), (204, values(3, 12)), (209, values(0, 1)))
    requests = [
        (0, (), 56, 72),
        (1, writes[:3], 32, 96),
        (0, writes[3:pending], 0, 0),
        (1, ((n, ()),), 202, 218),
        (0, (), 32, 48),
        (1, (), 0, n),
        (0, (), 0, n),
    ]
    for length in (1, 8, 9, 63, 64, 65):
        requests.append((length % 2, ((5, values(length, length)),), 4, 73))
        requests.append((1 - length % 2, (), 0, n))
    full = (0, values(4, n))
    left = (0, values(2, 9))
    right = (n - 1, values(1, 1))
    requests.extend((
        (0, (left, full, right), n - 1, n),
        (1, (right, full), 0, 0),
        (0, (full, right, full, (n, ())), 0, 1),
        (1, (left, right), 0, n),
        (0, (), 0, n),
    ))
    return kind, initial, tuple(requests)


def split_edits(job):
    """Insert one silent commit per patch and preserve all read positions."""
    kind, initial, requests = job
    transformed = []
    keep = []
    for mode, edits, lo, hi in requests:
        for edit in edits:
            transformed.append((1 - mode, (edit,), hi, hi))
        keep.append(len(transformed))
        transformed.append((mode, (), lo, hi))
    return (kind, initial, tuple(transformed)), keep


def projections(kind, rows):
    n = len(rows)
    return kind, rows, ((0, (), 0, n), (1, (), 0, n),
                        (1, (), 0, n // 2), (0, (), n // 2, n))


def limits():
    for kind in ("copy", "bitmap", "levels"):
        yield kind, (), ()
        yield kind, (), ((0, ((0, ()),), 0, 0), (1, (), 0, 0))
    alphabet = (0, 1, 126, 127, 128, 129, 254, 255)
    triples = tuple(map(bytes, product(alphabet, repeat=3)))
    for width in (1, 2, 3, 4, 5, 8):
        yield projections("levels", tuple((r * 3)[:width] for r in triples))
    for count in (63, 64, 65):
        for width in (count - 1, count, count + 1):
            rows = tuple(bytes((i * 53 + j * 71) % 256 for j in range(width))
                         for i in range(count))
            yield projections("levels", rows)
            yield projections("levels", rows[:-1] + (b"\xff",))
    for n in (4095, 4096, 4097):
        plain = (b"Ab x",) * (n - 1)
        yield projections("copy", plain + (b"Z" * 255,))
        yield projections("copy", plain + (b" " * 255,))
    yield projections("bitmap", tuple((1 << j) - 1 for j in range(256)))


def scrolling(width, q):
    # Only the one-byte rows at indices 1 and 4 are requested.
    hidden = bytes(i % 256 for i in range(width))
    rows = (b"x", b"A", hidden, b"y", b"B", b"z")
    reads = tuple((1, (), 4, 5) if t % 2 else (0, (), 1, 2) for t in range(q))
    return "levels", rows, reads


def stationary(width, q):
    # Both patches lie in the padded window. The last write always wins.
    hidden = bytes(i % 256 for i in range(width))
    edits = ((2, (hidden,)), (2, (b"x",)))
    reads = ((0, (), 1, 2),) + tuple((i % 2, edits, 1, 2) for i in range(q))
    return "levels", (b"x",) * 6, reads


def operand_counts(job, methods, expected):
    # Separate instrumentation after checking the unmodified plain bytes.
    # For these four-row scalar windows each min/max consumes the whole row.
    visits = [0]

    class Counted(bytes):
        def __iter__(self):
            visits[0] += len(self)
            return super().__iter__()

    kind, rows, requests = job
    annotated = tuple((mode, tuple((start, tuple(map(Counted, patch))) for start, patch in edits),
                       lo, hi) for mode, edits, lo, hi in requests)
    probe = kind, tuple(map(Counted, rows)), annotated
    counts = []
    for fn in methods:
        visits[0] = 0
        compare("instrumented", fn.__name__, expected, fn(probe))
        counts.append(visits[0])
    return tuple(counts)


def main(trial_path, target_path):
    original = load("original", trial_path).direct
    improved = load("target", target_path).improved
    saved = []

    def check(name, job):
        expected = reference(job)
        methods = (original, improved, lazy_levels) if job[0] == "levels" else (original, improved)
        for fn in methods:
            answer = fn(job)
            compare(name, fn.__name__, expected, answer)
            saved.append((name, fn.__name__, expected, answer))
        return expected

    palettes = {
        "copy": (b"", b"a b", b" A ", b"  ", b"z" * 255, b"X  y", b"B " * 127 + b"Z"),
        "levels": (b"\0\xff\x7f", b"\x80\xfe\x01", b"\xff" * 3,
                   b"\0" * 3, b"\x01\x02\x03", b"\x7f\x80\xff", b"\x81\x82\x83"),
        "bitmap": (0, (1 << 255) - 1, 1 << 254, 5, 8, 7, 1),
    }
    jobs = replies = 0
    for kind, palette in palettes.items():
        for i, job in enumerate(small(kind, palette[:2])):
            replies += len(check((kind, "small", i), job))
            jobs += 1
        for pending in (8, 9):
            job = boundaries(kind, palette, pending)
            truth = check((kind, pending), job)
            modified, keep = split_edits(job)
            split = check((kind, pending, "split"), modified)
            assert tuple(split[i] for i in keep) == truth
            jobs += 2
            replies += len(truth) + len(split)
    for i, job in enumerate(limits()):
        replies += len(check(("limits", i), job))
        jobs += 1

    print("case width repeats direct paired lazy (reading operands)")
    for generate in (scrolling, stationary):
        for width, q in ((1, 8), (256, 16), (16384, 64)):
            job = generate(width, q)
            truth = check((generate.__name__, width, q), job)
            jobs += 1
            replies += len(truth)
            counts = operand_counts(job, (original, improved, lazy_levels), truth)
            if generate is scrolling:
                assert counts == (q, 2 * (width + 3) * q, 2), counts
            else:
                assert counts == (q + 1, 8 + 2 * (width + 1) * q, 2), counts
            print(generate.__name__, width, q, *counts)

            # The hidden cell can become visible after a long series of hits
            # or misses. Check both modes on either side of a silent commit.
            extension = ((0, (), 2, 3), (1, (), 2, 3),
                         (1, ((2, (b"\x04\xf2",)),), 0, 0),
                         (0, (), 2, 3), (1, (), 2, 3))
            extended = job[0], job[1], job[2] + extension
            later = check((generate.__name__, "reveal", width), extended)
            assert later[:len(truth)] == truth
            jobs += 1
            replies += len(later)

    for name, fn, expected, actual in saved:
        compare(name, fn, expected, actual)
    print("PASS", jobs, "jobs", replies, "full replies per primary method",
          len(saved), "retained tuples")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Provide the original module and improved module in order")
    main(*sys.argv[1:])
