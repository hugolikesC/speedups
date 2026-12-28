"""Synthetic differential checks for the four new methods and the complete harness."""
import argparse
from collections import Counter
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from hashlib import sha256
from itertools import count, combinations, product
from pathlib import Path
from random import Random
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial as t
import tables
from build import build
from evidence import additions, find_counts, read_counts

READ = '''
def compute(row):
    if row[0] == 0:
        return row[1], row[1]
    return row[2], row[-1]

def special(rows, requests):
    return tuple(map(compute, rows))

def cases(seed):
    def job(offset):
        return tuple((i%2, i%4, seed%500+i*offset) for i in range(128)), ()
    return {"ordinary": job(0), "adverse": job(1)}
'''
FIND = '''
def project(row):
    return 10*row[0] + row[2]

def special(rows, requests):
    first = {}
    for i, row in enumerate(rows):
        first.setdefault(project(row), i)
    return tuple(first.get(k, -1) for k in requests)

def cases(seed):
    rows = tuple((i%7, seed%500, 0) for i in range(256))
    return {"ordinary": (rows, (0, 10, 20, LAST)*3),
            "adverse": (rows, (0, 50, 60, 400)*3)}
'''


def expect_error(error, fn, *args):
    try:
        fn(*args)
    except error:
        return
    raise AssertionError("expected " + error.__name__)


def differential(p, native):
    rng = Random(1)
    batches = 0

    def job(fn, rows, requests=()):
        nonlocal batches
        kind = "FIND" if requests else "READ"
        batches += 1
        if requests:
            keys = tuple(map(fn, rows))
            answer = tuple(keys.index(q) if q in keys else -1 for q in requests)
            calls, detail = find_counts(rows, requests, answer, -1 in answer)
        else:
            answer = tuple(map(fn, rows))
            calls, detail = read_counts(p, fn, rows, p.stamp(kind, answer, len(rows)))

        def metered(row):
            nonlocal seen
            seen += 1
            return fn(row)

        for name, solve in additions(kind, metered, native).items():
            seen = 0
            result = solve(rows, requests)
            p.need(p.stamp(kind, result, len(answer)) == ascii(answer).encode("ascii")
                   and seen == calls[name] and detail["minimum"] <= seen <= len(rows), name)

    for n in (128, 129, 731, 768):
        rows = tuple((i % 2, i % 4, i, i % 7) for i in range(n))
        job(lambda r: (1, 2), rows)
        job(lambda r: r[2] if r[0] else -1, rows)
        job(lambda r: (r[-4], r[1], r[-1], r[1]), rows)
        job(lambda r: r[r[0] + 1], rows)
        job(lambda r: r[2], rows)
        rows = tuple(((-1 if i % 3 else -2), i, -(1 << 30), (1 << 30) - 1) for i in range(n))
        job(lambda r: r[0] + r[-1] + r[2], rows)
        job(lambda r: sum(r[i] for i in range(20)),
            tuple(tuple([i % 3] * 20) for i in range(n)))

    for _ in range(36):
        n, cutoff = rng.randrange(128, 769), rng.randrange(2, 80)
        rows = tuple((rng.randrange(cutoff), rng.randrange(3), i, i % 7) for i in range(n))
        job(lambda r: (r[0], r[1]) if r[0] % 5 else (r[0], r[-1]), rows)
        job(lambda r: r[1] if r[0] % 3 else r[2], rows)

    for n in (256, 1024, 2048):
        rows = tuple((i % 101, i, i % 7) for i in range(n))
        job(lambda r: r[0], rows, (1, 2) * 6)
        job(lambda r: r[0], rows, (100, 10, -1, 10) * 4)
        job(lambda r: r[0], rows, (11, 1, -1, -2) * 4)
        job(lambda r: r[0], rows, (-1, -2) * 10)
        job(lambda r: -1 if r[0] % 3 else -2, rows, (-2, -1) * 10)

    # All requested keys have the same Python integer hash.
    stride = sys.hash_info.modulus << 350
    rows = tuple((i % 100, i % 3, i) for i in range(1024))
    for start in (-10, 0, 5):
        job(lambda row: stride * row[0], rows, tuple(stride * i for i in range(start, start + 96)))
    job(lambda r: r[1] - (1 << 340), rows, tuple(i % 3 - (1 << 340) for i in range(96)))
    return batches


def certificates():
    # For each partial observation, collect every compatible answer. A singleton
    # certifies that no unseen completion can change the first-match tuple.
    requests = (0, 1)
    count = 0
    for rows in ((0, 1, 2), (0, 0, 1, 2), (0, 1, 2, 3), (0, 1, 2, 0, 3)):
        d = len(set(rows))
        worlds = {}
        for assignment in product(range(4), repeat=d):
            keys = tuple(assignment[i] for i in rows)
            answer = tuple(keys.index(q) if q in keys else -1 for q in requests)
            worlds[assignment] = answer
        for absent in (None, True, False):
            valid = {a: out for a, out in worlds.items()
                     if absent is None or ((-1 in out) == absent and len(set(a)) < len(rows))}
            best = {}
            for size in range(d + 1):
                for observe in combinations(range(d), size):
                    seen = {}
                    for a, out in valid.items():
                        view = tuple(a[i] for i in observe)
                        seen.setdefault(view, set()).add(out)
                    for a in valid:
                        if len(seen[tuple(a[i] for i in observe)]) == 1:
                            best.setdefault(a, size)
            for a, answer in valid.items():
                _, detail = find_counts(rows, requests, answer, -1 in answer)
                if absent is None:
                    assert best[a] == detail["minimum"]
                else:
                    assert detail["conditional_lower"] <= best[a] <= detail["conditional_upper"]
                count += 1
    return count


def errors(native):
    rows = tuple((i & 1, i, i) for i in range(128))

    def fail(row):
        if row[0]:
            raise LookupError("deliberate")
        return 0

    for _ in range(8):
        for name, solve in additions("READ", fail, native).items():
            expect_error(LookupError, solve, rows, ())
        for name, solve in additions("FIND", fail, native).items():
            expect_error(LookupError, solve, rows * 2, (-1, 0) * 6)
    expect_error(ValueError, native.read, fail, ((1,) * 21,), ())
    expect_error(ValueError, native.read, fail, ((1,), (1, 2)), ())
    expect_error(ValueError, native.find, fail, rows, (0,) * 97)
    expect_error(IndexError, native.read, lambda r: r[5], rows, ())
    old = native.read(lambda r: (r[0], r[1]), rows, ())
    for _ in range(3):
        native.read(lambda r: r[-1], rows, ())
    assert old == tuple((r[0], r[1]) for r in rows)


def smoke(p, native, path, temp):
    case_dir = temp / "cases"
    for code, script in (("A", READ), ("B", FIND.replace("LAST", "-1")),
                         ("D", FIND.replace("LAST", "30"))):
        (case_dir / code).mkdir(parents=True)
        (case_dir / code / "workload.py").write_text(script, encoding="utf-8")
    frozen = t.freeze(p, "fresh", case_dir, [])
    env = dict(python="3.13.0", os="test", machine="mock", hash_seed=p.HASH_SEED)
    with patch.object(t, "tick", count(1, 17).__next__), patch.object(p, "environment", lambda: env):
        record = t.record(p, "fresh", case_dir, frozen, native, sha256(path.read_bytes()).hexdigest(), True)
    path_out = temp / "test.json"
    p.save(path_out, record)
    result = t.verify(p, "fresh", case_dir, frozen, p.read(path_out), native)
    assert len(result["jobs"]) == 12
    for row in result["jobs"].values():
        scored = row["order"][1:]
        assert all(set(col) == set(t.METHODS) for col in zip(*scored))
        neighbors = Counter(pair for seq in scored for pair in zip(seq, seq[1:]))
        assert len(neighbors) == 56 and set(neighbors.values()) == {1}
    output = StringIO()
    with redirect_stdout(output):
        tables.render(p, "fresh", frozen, [result])
    assert "Enrolled 3/99" in output.getvalue() and "D/ordinary" in output.getvalue()
    for index in range(6):
        bad = deepcopy(result)
        row = next(iter(bad["jobs"].values()))
        if index == 0:
            row["ns"]["Native"][0] = True
        elif index == 1:
            row["ns"]["General"].pop()
        elif index == 2:
            row["detail"]["minimum"] += 1
        elif index == 3:
            row["calls"]["Next"] -= 1
        elif index == 4:
            row["order"][1].reverse()
        else:
            bad["sequence"].reverse()
        expect_error(ValueError, t.verify, p, "fresh", case_dir, frozen, p.seal(bad))
    (case_dir / "D/workload.py").write_text(FIND.replace("LAST", "-1"))
    expect_error(ValueError, t.enrolled, p, "fresh", case_dir, frozen)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--native", type=Path)
    ap.add_argument("--parent", type=Path, default=t.HERE.parent)
    args = ap.parse_args()
    p = t.prior(args.parent.resolve())
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        path = args.native or build(temp / "extension")
        native = t.binary(path)
        n = differential(p, native)
        errors(native)
        smoke(p, native, path, temp)
    print("passed", n, "batches per method,", certificates(),
          "certificate checks, exceptions and synthetic record checks")


if __name__ == "__main__":
    main()
