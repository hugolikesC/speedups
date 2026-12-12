"""Compare the public dense API with independent small exact orderings."""

from __future__ import annotations

import argparse
import math
import random
import struct
from array import array
from fractions import Fraction
from itertools import chain

from dense import DenseIndex, _library
from .oracle import cosine_key, exact_dot, fixture_cases, rank, stress_cases


def _raw(bits):
    return struct.unpack(">f", struct.pack(">I", bits))[0]


def batches():
    """Deterministic raw patterns, panel boundaries and accumulator challenges."""
    random_bits = random.Random(374128).getrandbits
    for d, n, m, k in ((1, 7, 1, 7), (2, 8, 4, 1), (3, 9, 7, 5), (7, 15, 4, 9),
                       (8, 16, 7, 17), (9, 17, 17, 4), (15, 31, 1, 1),
                       (16, 32, 7, 5), (17, 33, 4, 7), (65, 17, 7, 1)):
        for tag, exps in (("wide", (0, 1, 2, 86, 126, 127, 167, 253, 254)),
                          ("narrow", (87, 88, 126, 127, 128, 165, 166))):
            def vector():
                return [_raw(random_bits(1) << 31 |
                             exps[random_bits(8) % len(exps)] << 23 |
                             random_bits(23)) for _ in range(d)]
            rows = [vector() for _ in range(n-3)]
            rows.extend([[0.]*d, rows[0], [-x for x in rows[0]]])
            qs = [vector() for _ in range(m)]
            if m >= 4:
                qs[1:4] = rows[-3:]
            yield f"raw-{tag}-{d}-{n}-{m}", qs, rows, k

    t = 2.**-149
    # Exercise 30-bit boundaries and both signs of long borrows. A positive or
    # negative perturbation of 2**-298 can change the order of the large dots.
    for s in (0, 1, 13, 14, 15, 29, 30, 31, 126, 253, 254, 255, 493, 494, 495, 506):
        a = 2.**(min(s, 253)-126)
        b = 2.**(max(0, s-253)-126)
        rows = [[sign*b, c*t] for sign in (-1, 1) for c in (0, -2, 1, -1, 2)]
        qs = [[a, t], [-a, t], [a, -t], [-a, -t]]
        yield f"borrow-{s}", qs, rows, len(rows)

    # A unit in the last place, half-ULP, guard and sticky from different limbs.
    for e in (-25, -24, -23, -7, -6, -5, 0, 1, 2, 3, 6, 7, 8, 23, 24, 25, 122):
        q = [1.]*4
        rows = [[sign*2.**e, j*2.**(e-53), r*2.**(e-95), 0.]
                for sign in (1, -1) for j in (1, 3) for r in (-1, 0, 1)]
        rows.extend([[2.**e, -2.**(e-54), r*2.**(e-95), 0.] for r in (-1, 0, 1)])
        yield f"round-{e}", [q], rows, len(rows)

    # Deliberate near ties at the edges of a potential binary32 fast path.
    for lo, hi in ((-41, 39), (-40, 39), (-40, 40)):
        a, b = 2.**hi, 2.**lo
        qs = [[a, b, a], [a, -b, a], [a, 0., a], [-a, b, -a]]
        rows = [[a, c*b, -a] for c in (-1, 1, -3, 2, 0, 1, -2, 3, 3)]
        yield f"range-{lo}-{hi}", qs, rows, 4

    a, u = 2.**-40, 2.**-63
    # (a+u)(a+j*u)-a(a+(j+1)*u) = j*2**-126.
    rows = [[s*(a+j*u), -s*(a+(j+1)*u)] for s in (1, -1) for j in (0, 1, 3, 2)]
    q = [a+u, a]
    yield "small-residual", [q, q[::-1], [-x for x in q], rows[0]], rows, 8

    for d in (65, 4096, 4097):
        # In a sequential binary32 sum each half-ULP at 1 rounds away.
        rows = [[1.] + [2.**-24]*(d-2) + [-1.],
                [1.] + [0.]*(d-2) + [-1. + 2.**-13], [0.]*d]
        yield f"accumulate-{d}", [[1.]*d]*(4 if d == 65 else 1), rows, 2


def _check_score(q, row, metric, score):
    if metric == "dot":
        # Rational conversion rounds directly to nearest-even binary64.
        return score == float(exact_dot(q, row))
    if not math.isfinite(score) or abs(score) > 1.:
        return False
    exact = cosine_key(q, row)
    shown = Fraction.from_float(score)
    # Compare signed squares as rationals. A cosine may be normal in
    # binary64 while its square rounds to zero in the same format.
    return abs(exact - shown*abs(shown)) * 2**44 <= abs(exact)


def check(backend, layout, precision="auto"):
    calls = scores = 0
    totals = dict(fast_queries=0, double_rechecks=0, exact_rechecks=0)

    def exercise(name, qs, rows, k, metric, expected):
        nonlocal calls, scores
        d = len(qs[0])
        kwargs = dict(backend=backend, layout=layout, metric=metric, precision=precision)
        if calls & 1:
            data = array("f", chain.from_iterable(rows))
            obj = DenseIndex.from_flat(data, d, **kwargs)
        else:
            obj = DenseIndex(iter(rows), dimension=d, **kwargs)
        context = (backend, layout, precision, name, metric, k)
        for only in (True, False):
            result, stats = obj.search_many(iter(qs), k=k, ids_only=only, with_stats=True)
            if only:
                for field in totals:
                    totals[field] += stats[field] or 0
            ids = result if only else [[i for i, _ in got] for got in result]
            if ids != expected:
                raise AssertionError((context, expected, ids))
        for q, got in zip(qs, result, strict=True):
            for i, score in got:
                if not _check_score(q, rows[i], metric, score):
                    raise AssertionError((context, i, score))
                scores += 1
        calls += 1

    for name, q, rows, k, metric, expected in chain(fixture_cases(), stress_cases()):
        exercise(name, [q], rows, k, metric, [expected])
    for name, qs, rows, k in batches():
        for metric in ("dot", "cosine"):
            expected = [rank(q, rows, k, metric) for q in qs]
            exercise(name, qs, rows, k, metric, expected)
    if backend == "native":
        if precision == "auto" and not all(totals.values()):
            raise AssertionError(("unexercised automatic comparison path", totals))
        if precision == "double" and (totals["fast_queries"] or totals["double_rechecks"]):
            raise AssertionError(("unexpected binary32 path", totals))
    return calls, scores, totals


def check_blocks(layout, precision):
    """An early ID tied with or slightly ahead of a later block's best pivot."""
    checks = skipped = 0
    for block in (8, 16, 24):
        for a, b in ((1., 0.), (2.**39, 2.**-40),
                     (float.fromhex("0x1.fffffep127"), 2.**-149)):
            q = [a, b]
            opposite = [-a, -b]
            origin = [0., 0.]
            # First block's last row beats or ties the highest pivot in the
            # last block. The negative middle block is safe to prune for q.
            rows = [origin]*(block-1) + [q] + [opposite]*block + [[a, 0.]]*3
            qs = [q, opposite, origin, [a, -b], [0., a], [0., -a], [a, 0.]]
            obj = DenseIndex(rows, layout=layout, precision=precision,
                             backend="native", block_size=block)
            for metric in ("dot", "cosine"):
                for k in (1, 2):
                    expected = [rank(query, rows, k, metric) for query in qs]
                    ids, stats = obj.search_many(qs, k, metric, ids_only=True, with_stats=True)
                    if expected[0][0] != block-1 or ids != expected:
                        raise AssertionError((layout, precision, block, a, b, metric, k, ids))
                    if stats["skipped_rows"] < block:
                        raise AssertionError(("expected a pruned block", stats))
                    skipped += stats["skipped_rows"]
                    checks += 1
    return checks, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--python-only", action="store_true")
    mode.add_argument("--require-native", action="store_true")
    args = parser.parse_args()
    targets = [("python", "rows", "auto")]
    if not args.python_only:
        lib, reason = _library()
        if lib is not None:
            targets.extend(("native", layout, precision)
                           for layout in ("rows", "packed")
                           for precision in ("auto", "double"))
        elif args.require_native:
            parser.error(f"native build unavailable: {reason}")
        else:
            print(f"Skipping optional native layouts ({reason})")
    for backend, layout, precision in targets:
        calls, scores, totals = check(backend, layout, precision)
        print(f"{backend}/{layout}/{precision} passed {calls} batches in both output modes, "
              f"{scores} displayed scores checked")
        if backend == "native":
            print("  IDs-only stats", totals)
            grouped, skipped = check_blocks(layout, precision)
            print(f"  {grouped} grouped batches passed, {skipped} row visits skipped")


if __name__ == "__main__":
    main()
