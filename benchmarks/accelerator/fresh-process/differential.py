"""Exercise independent algorithms on the same inputs, without timing calls."""
import argparse
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check
import direct
import wire
from roster import PYTHON, APPS, get


def stress(kind):
    rng = random.Random(103934)
    zero = (b"" if kind == "text" else ())
    yield zero, ()
    for n in (1, 2, 17, 64, 65, 207, 256, 501, 2049):
        q = 300
        spans = [(0, 0), (0, n), (n, n), (n-1, n), (0, 1)] * 9
        spans.extend(tuple(sorted(rng.choices(range(n+1), k=2))) for _ in range(q))
        spans = tuple(spans)
        extremes = (-2**31, 2**31-1)
        numbers = tuple(rng.choices((-5, 4, 6, *extremes), k=n))
        if kind == "span":
            for a in (numbers, tuple(range(n)), tuple(reversed(range(n)))):
                yield a, spans
                yield a, tuple(sorted(spans))
        elif kind == "rect":
            pairs = tuple((a, b) for a, b in zip(numbers, reversed(numbers)))
            qs = tuple((l, r, rng.choice(numbers), rng.choice(numbers)) for l, r in spans)
            yield pairs, qs
            yield pairs, tuple((*s, *extremes) for s in spans)
            yield tuple(zip(range(n), numbers)), tuple((*s, l, r)
                    for s, (l, r) in zip(spans, reversed(spans)))
        elif kind == "text":
            for data in (b"z"*n, (b"ab\0ab\xff"*n)[:n], rng.randbytes(n)):
                patterns = (data[:1], data[-1:], data[:2], data[:64], b"\0", b"ba", b"b"*64)
                yield data, tuple((*s, rng.choice(patterns)) for s in spans)
                yield data, tuple((*s, data[l:min(n, l+6)] or b"x")
                                  for s, (l, r) in zip(spans, reversed(spans)))
        else:
            questions = tuple((rng.randrange(n), rng.randrange(n)) for _ in range(q))
            chain = tuple((i+1,)*(1+(i%2)) for i in range(n-1))
            yield chain + ((),), questions
            yield chain + ((0,),), questions
            yield tuple(tuple(rng.choices(range(n), k=2)) for _ in range(n)), questions
            yield ((),)*n, questions
            yield tuple(() if i == 0 else (i//2,) for i in range(n)), questions


def cases(kind, small, apps):
    for seed in range(small):
        for name, data, qs in check.tiny(seed):
            if name == kind:
                yield data, qs
    yield from stress(kind)
    if apps:
        for code in APPS[kind]:
            gen = get("applications", kind, code)
            for n, q in ((1, 0), (1, 4), (409, 75), (2476, 200)):
                args = (3764, n, q)
                data, qs = gen(*args)
                assert n == len(data) and q == len(qs), (kind, code, args)
                assert check.same(gen(*args), (data, qs))
                yield data, qs


def verify(kind, names, small, apps):
    candidates = [(k, get("algorithms", kind, k)) for k in names]
    total = batches = 0
    for i, (data, qs) in enumerate(cases(kind, small, apps)):
        raw = wire.encode(kind, data, qs)
        assert check.same(wire.decode(raw), (kind, data, qs)), (kind, i)
        expected = direct.SOLVE[kind](data, qs)
        for code, fn in candidates:
            actual = fn(data, qs)
            assert check.same(actual, expected), (kind, code, i)
            if i % 23 == 0:
                assert check.same(fn(data, ()), ())
                assert check.same(fn(data, qs[::-1]), expected[::-1])
        batches += 1
        total += len(qs)
    print(kind, len(candidates), "algorithms", batches, "batches",
          total * len(candidates), "primary answers", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind", choices=tuple(PYTHON))
    p.add_argument("--small", type=int, default=200)
    p.add_argument("--applications", action="store_true")
    p.add_argument("--code")
    options = p.parse_args()
    if options.code and not options.kind:
        p.error("choose a family for a single candidate")
    for k in (PYTHON if options.kind is None else (options.kind,)):
        names = [options.code] if options.code else PYTHON[k]
        verify(k, names, options.small, options.applications)
