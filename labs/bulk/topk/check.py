"""Deterministic, literal correctness checks for weighted Boolean ranking."""

from __future__ import annotations

import contextlib
import io
import itertools
import json
import random
import sys

if __package__:
    from .topk import Cut, FixedSubset, Records, Scores, main
else:
    from topk import Cut, FixedSubset, Records, Scores, main

queries = 0
matrices = 0


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


def reject(fn):
    try:
        fn()
    except (ValueError, IndexError, SystemExit):
        return
    raise AssertionError("invalid input accepted")


def direct(rows, weights):
    return [sum(w for j, w in enumerate(weights) if row & (1 << j))
            for row in rows]


def check_query(scores, expected, k, eligible, ranked=None):
    global queries
    indices = [i for i in range(len(expected))
               if eligible is None or eligible & (1 << i)]
    indices.sort(key=lambda i: (-expected[i], i))
    result = [(i, expected[i]) for i in indices[:k]]
    if result:
        threshold = result[-1][1]
        above = sum(1 << i for i in indices if expected[i] > threshold)
        tied = sum(1 << i for i in indices if expected[i] == threshold)
        selected = sum(1 << i for i, _ in result)
        expanded = [(i, expected[i]) for i in indices if expected[i] >= threshold]
        cut = Cut(threshold, above, tied, selected)
    else:
        expanded, cut = [], Cut(None, 0, 0, 0)
    expect(scores.topk(k, eligible) == result, "strict ranking mismatch")
    expect(scores.topk(k, eligible, ties=True) == expanded, "boundary tie mismatch")
    expect(scores.cut(k, eligible) == cut, "cut mask mismatch")
    if ranked is None:
        ranked = scores.ranked()
    expect(ranked.cut(k, eligible) == cut, "ranked cutoff mismatch")
    expect(ranked.topk(k, eligible) == result, "ranked strict mismatch")
    expect(ranked.topk(k, eligible, ties=True) == expanded, "ranked ties mismatch")
    queries += 1


def plane_snapshot():
    planes = [(1, 1)]
    scores = Scores(3, 0, planes)
    ranked = scores.ranked()
    expect(ranked.cut(1) == Cut(1, 0, 1, 1), "initial indexed cut mismatch")
    planes[0] = (1, 2)
    expect([scores.score(i) for i in range(2)] == [1, 0], "caller replaced a plane")
    check_query(scores, [1, 0], 1, None, ranked)
    planes.clear()
    check_query(scores, [1, 0], 1, None)

    # A caller can also supply a mutable pair with the same two integers.
    pair = [1, 3]
    tied = Scores(7, -2, [pair])
    ranked = tied.ranked()
    pair[1] = 4
    check_query(tied, [-1, -1, -2], 1, None, ranked)


def check_matrix(rows, width):
    global matrices
    board = Records.from_rows(iter(rows), width)
    columns = tuple(sum(1 << i for i, row in enumerate(rows) if row & (1 << j))
                    for j in range(width))
    expect(board.n == len(rows) and board.columns == columns, "transpose mismatch")
    matrices += 1
    return board


def exhaustive():
    rows = tuple(range(8))
    board = check_matrix(rows, 3)
    for ws in itertools.product((-2, 0, 3), repeat=3):
        scores, expected = board.weigh(ws), direct(rows, ws)
        expect([scores.score(i) for i in rows] == expected, "signed score mismatch")
        ranked = scores.ranked()
        for mask in range(256):
            for k in (0, 1, 2, 4, 9):
                check_query(scores, expected, k, mask, ranked)


def boundaries():
    rng = random.Random(90821)
    for width in (0, 1, 2, 3, 7, 8, 9, 15, 16, 17, 24, 31, 32, 33, 63, 64, 65):
        for n in (0, 1, 2, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65, 129):
            rows = [rng.getrandbits(width) for _ in range(n)]
            board = check_matrix(rows, width)
            ws = [rng.randint(-27, 29) for _ in range(width)]
            scores, expected = board.weigh(iter(ws)), direct(rows, ws)
            expect([scores.score(i) for i in range(n)] == expected, "score mismatch")
            ranked = scores.ranked()
            for k, mask in ((0, None), (1, None), (11, rng.getrandbits(n)), (n + 1, None)):
                check_query(scores, expected, k, mask, ranked)
    for n in (255, 256, 257, 1023, 1024, 1025, 2049):
        rows = [rng.getrandbits(24) for _ in range(n)]
        board = check_matrix(rows, 24)
        ws = [0, -1, 1, (1 << 257) + 9, -(1 << 510), 7] * 4
        expected = direct(rows, ws)
        scores = Records(n, board.columns).weigh(ws)
        for k in (1, 7, 19, 64):
            check_query(scores, expected, k, rng.getrandbits(n))
        # Every score is negative and tied. Also exercises selecting a
        # large prefix of a noncontiguous tie mask.
        fixed = Records(n, [(1 << n) - 1, 0]).weigh([-17, 8])
        for k in (1, 8, 9, 127, n):
            check_query(fixed, [-17] * n, k, rng.getrandbits(n))


def fixed_subsets():
    count = 0
    rng = random.Random(293)
    for width in (0, 1, 7, 8, 9, 24, 33):
        for n in (0, 1, 31, 511, 512, 513, 1025):
            rows = [rng.getrandbits(width) for _ in range(n)]
            for mask in (None, 0, rng.getrandbits(n)):
                pool = FixedSubset(rows, width, mask)
                for ws in ([rng.randint(-5, 5) for _ in range(width)],
                           [-255] + [0] * (width - 1) if width else [],
                           [256] + [0] * (width - 1) if width else [],
                           [0] * width):
                    expected = direct(rows, ws)
                    ids = [i for i in range(n) if mask is None or (mask >> i) & 1]
                    ids.sort(key=lambda i: (-expected[i], i))
                    for k in (0, 1, 9, n + 1):
                        ordinary = [(i, expected[i]) for i in ids[:k]]
                        inclusive = [(i, expected[i]) for i in ids
                                     if ordinary and expected[i] >= ordinary[-1][1]]
                        expect(pool.topk(ws, k) == ordinary, "fixed subset ranking mismatch")
                        expect(pool.topk(ws, k, ties=True) == inclusive, "fixed subset tie mismatch")
                        count += 1
    reject(lambda: FixedSubset([0], 2, 2))
    reject(lambda: FixedSubset([1], 1).topk([True], 1))
    reject(lambda: FixedSubset([1], 1).topk([], 1))
    reject(lambda: FixedSubset([1], 1).topk([5], 2, ties=2))
    return count


def run_json(data):
    previous = sys.stdin
    out = io.StringIO()
    try:
        sys.stdin = io.StringIO(json.dumps(data))
        with contextlib.redirect_stdout(out):
            main()
    finally:
        sys.stdin = previous
    return json.loads(out.getvalue())


def errors():
    board = Records.from_rows([0, 1], 1)
    scores = board.weigh([-5])
    reject(lambda: Records(-1, []))
    reject(lambda: Records(2, [4]))
    reject(lambda: Records.from_rows([2], 1))
    reject(lambda: Records.from_rows([-1], 3))
    reject(lambda: Records.from_rows([True], 3))
    reject(lambda: Records.from_rows([], -1))
    reject(lambda: board.weigh([1, 2]))
    reject(lambda: board.weigh([1.0]))
    reject(lambda: board.weigh([False]))
    reject(lambda: scores.topk(-1))
    reject(lambda: scores.topk(2, -1))
    reject(lambda: scores.topk(2, 4))
    reject(lambda: scores.topk(2, ties=1))
    reject(lambda: scores.ranked().topk(2, 4))
    reject(lambda: scores.ranked().topk(2, ties=1))
    reject(lambda: scores.cut(1.5))
    reject(lambda: scores.cut(1, 4))
    reject(lambda: scores.score(-1))
    reject(lambda: scores.score(2))
    data = {"rows": [5, 6, 0, 1, 3, 7, 1], "weights": [4, -5, 7],
            "k": 2, "eligible": 126, "ties": True}
    expect(run_json(data) == [[5, 6], [3, 4], [6, 4]], "JSON mismatch")
    reject(lambda: run_json(dict(data, unknown=2)))
    reject(lambda: run_json(dict(data, rows="bad")))
    reject(lambda: run_json({}))


if __name__ == "__main__":
    plane_snapshot()
    exhaustive()
    boundaries()
    errors()
    subsets = fixed_subsets()
    print(f"Passed {queries:,} ranking, tie and cutoff comparisons "
          f"and {matrices:,} matrix checks plus {subsets:,} fixed-subset checks. Invalid inputs rejected.")
