"""Offline checks for complete outputs, reset edges and repeated calls."""

from itertools import product
from random import Random

from trial import cases, direct, strong, optimized, label


def oracle(payload):
    """Flatten pages and simulate one token at a time without caching."""
    name, setting, jobs = payload
    replies = []
    for state, pages in jobs:
        out = []
        line = 'x' * state
        for x in b''.join(pages):
            if name == 'columns':
                if not x:
                    line = ''
                    out.append(255)
                else:
                    word = 'x' * x
                    trial = line + ' ' + word if line else word
                    line = word if len(trial) > setting else trial
                    out.append(len(line) - x)
                state = len(line)
            elif name == 'stock':
                state = 0 if x == 255 else min(setting, max(0, state + x - 127))
                out.append(state)
            else:
                level, state = divmod(state + x if x else 0, setting)
                out.append(255 * level)
        replies.append((state, bytes(out)))
    return tuple(replies)


def check(payload):
    expected = oracle(payload)
    saved = []
    for f in (direct, strong, optimized):
        actual = f(payload)
        if type(actual) is not tuple or actual != expected:
            raise AssertionError(f.__name__)
        for pair in actual:
            if type(pair) is not tuple or type(pair[0]) is not int or type(pair[1]) is not bytes:
                raise AssertionError("invalid output type")
        saved.append(actual)
    return saved, expected


def examples():
    names = label()
    assert len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert tuple(batch) == ('first', 'second', 'third', 'adverse')
        assert batch == cases(seed)
        for key, payload in batch.items():
            assert payload != cases(3 - seed)[key]
            operation, option, jobs = payload
            assert type(payload) is tuple and type(jobs) is tuple
            assert operation.isascii() and type(option) is int
            for job in jobs:
                start, pages = job
                assert type(job) is tuple and type(start) is int
                assert type(pages) is tuple and all(type(p) is bytes for p in pages)
            answers, expected = check(payload)
            assert max(len(repr(payload)), len(repr(expected))) < 2**20
            saved.append((answers, expected))
    return saved


def stress():
    for name, setting, top, symbols in (
        ('columns', 5, 5, (0, 2, 4)),
        ('stock', 9, 9, (255, 123, 132)),
        ('dither', 7, 6, (0, 3, 6)),
    ):
        pages = [bytes(p) for n in range(4) for p in product(symbols, repeat=n)]
        check((name, setting, ()))
        check((name, setting, tuple((s, ()) for s in range(top + 1))))
        # Every pair, every incoming state, both orders and a duplicate.
        for a in pages:
            jobs = tuple((s, (a, b, a)) for b in pages for s in range(top + 1))
            check((name, setting, jobs))

    for seed in (1, 2):
        rng = Random(seed)
        pool = [bytes(rng.randrange(256) for _ in range(17)) for _ in range(9)]
        pool += [b'', b'\xff\xff', b'\0\0', b'\x7f\xff', b'\xff\x7f']
        for name, setting, top in (('stock', 255, 255), ('dither', 255, 254),
                                   ('columns', 255, 255)):
            jobs = []
            for _ in range(60):
                order = tuple(rng.choice(pool) for _ in range(rng.randrange(12)))
                jobs.append((rng.randrange(top + 1), order))
                jobs.append((top, tuple(memoryview(p).tobytes() for p in order)))
            check((name, setting, tuple(jobs)))


def main():
    saved = examples()
    stress()
    for answers, expected in saved:
        if any(ans != expected for ans in answers):
            raise AssertionError("old answer changed")
    print("All checks passed")


if __name__ == '__main__':
    main()
