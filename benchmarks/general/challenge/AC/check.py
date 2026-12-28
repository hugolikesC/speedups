"""Run with the reviewed trial.py as the single command-line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def _small_oracle(job):
    kind, data, font, queries = job
    out = []
    for token, lo, hi in queries:
        part = data[lo:hi]
        if kind == "stock":
            value = max(128 * i - sum(part[:i]) for i in range(len(part) + 1))
        elif kind == "width":
            value = sum(font[a][b] for a, b in zip(b"\0" + part, part))
        else:
            value = max((x - y for i, y in enumerate(part) for x in part[i:]), default=0)
        out.append((token, value))
    return tuple(out)


def _compare(target, job, small=False):
    expected = _small_oracle(job) if small else target.direct(job)
    for f in (target.direct, target.strong, target.optimized, competitor):
        got = f(job)
        assert type(got) is tuple and got == expected
        assert all(type(pair) is tuple and len(pair) == 2 and
                   all(type(x) is int for x in pair) for pair in got)
    return got, expected


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        rng = Random(seed)
        for name, job in target.cases(seed).items():
            saved.append(_compare(target, job))
            queries = job[-1]
            print(seed, name, len(queries), sum(b - a for _, a, b in queries))
            # Interleave distant regions and repeat identical tokens and ranges.
            mid = len(queries) // 2
            mixed = tuple(q for pair in zip(queries[:mid], queries[mid:]) for q in pair)
            saved.append(_compare(target, job[:3] + (mixed * 3 + queries[::-1],)))

        font = tuple(bytes(rng.randrange(256) for _ in range(8)) for _ in range(8))
        for n in range(10):
            spans = [(i % 3 - 1, i, j) for i in range(n + 1) for j in range(i, n + 1)]
            rng.shuffle(spans)
            for kind in ("stock", "rise", "width"):
                config = font if kind == "width" else None
                alphabet = bytes(range(8)) if config else bytes((0, 127, 128, 129, 255))
                data = bytes(rng.choice(alphabet) for _ in range(n))
                for queries in ((), tuple(spans + spans[:3])):
                    saved.append(_compare(target, (kind, data, config, queries), True))

    data = bytes(range(256)) * 2
    windows = ((-1, 0, 512), (0, 1, 511), (0, 0, 0), (-1, 255, 257))
    singles = tuple((1, i, i + 1) for i in range(512))
    for kind in ("rise", "stock"):
        for raw in (data, data[::-1], b"\x80" * 512):
            for queries in (windows * 35, singles, windows + singles):
                saved.append(_compare(target, (kind, raw, None, queries)))
    assert all(got == expected for got, expected in saved)
    print(len(saved), "jobs passed, including saved outputs and exact tuple and integer types.")


if __name__ == "__main__":
    main(argv[1])
