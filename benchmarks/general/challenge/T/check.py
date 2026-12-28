"""Pass the path to the reviewed trial.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def verify(target, payload):
    _, rows, _, edits = payload
    expected = target.direct(payload)
    assert type(expected) is tuple and len(expected) == len(edits) + 1
    old = competitor(payload)
    for result in (old, target.strong(payload), target.optimized(payload),
                   competitor(payload)):
        assert type(result) is tuple and len(result) == len(expected)
        assert all(type(frame) is bytes and len(frame) == len(rows) for frame in result)
        assert result == expected, (payload[0], len(rows), len(edits))
    assert old == expected


def edges(target):
    for kind in ("machines", "exclude", "delivery"):
        verify(target, (kind, (), (), ()))
    verify(target, ("machines", ((), ()), (), ()))
    verify(target, ("exclude", (b"", b"xyz"), (), ()))
    verify(target, ("delivery", ((0, 1), (0, 1)), (), ()))
    verify(target, ("machines", ((1, 2, 4), (1, 2, 4), (0, 0, 0), (1, 0, 4)),
                    (1, 2, 4), ((1, 0), (0, 0), (2, 0), (2, 4), (0, 1), (2, 0))))
    verify(target, ("exclude", (b"a\x00ba", b"abab", b"ab", b"ab", b""),
                    (b"ab", b"ab", b""), ((2, b"q"), (0, b"a"), (1, b"b"),
                    (0, b"ab"), (1, b"ab"), (1, b"ab"), (0, b"\x00b"))))
    pts = ((3, 4), (-3, -4), (0, 0), (3, 4), (0, 1))
    for radius in (0, 25):
        verify(target, ("delivery", pts, ((0, 0, radius),) * 3,
                        ((0, (0, 0, 24)), (1, (3, 4, 0)), (2, (0, 0, 100)),
                         (1, (0, 0, 25)), (0, (0, 0, 25)))))
    verify(target, ("delivery", (), ((0, 0, 1),), ((0, (1, 2, 3)),)))


def varied(target, seed):
    rng = Random(seed)
    for n, m in ((1, 1), (7, 3), (8, 2), (17, 8), (36, 12)):
        for kind in ("machines", "exclude", "delivery"):
            if kind == "machines":
                rows = tuple(tuple(1 << rng.randrange(8) for _ in range(m))
                             for _ in range(n))
                pool = tuple(rng.randrange(256) for _ in range(16)) + (0, 0, 0)
            elif kind == "exclude":
                rows = tuple(bytes(rng.randrange(4) for _ in range(18)) for _ in range(n))
                pool = tuple(row[:rng.randrange(1, 5)] for row in rows) + (b"", b"z")
            else:
                rows = tuple((rng.randrange(-6, 7), rng.randrange(-6, 7)) for _ in range(n))
                pool = tuple((rng.randrange(-3, 4), rng.randrange(-3, 4),
                              rng.randrange(18) ** 2) for _ in range(15))
            initial = tuple(rng.choice(pool) for _ in range(m))
            edits = tuple((rng.randrange(m), rng.choice(pool)) for _ in range(57))
            verify(target, (kind, rows, initial, edits))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    edges(target)
    for seed in (1, 2):
        for payload in target.cases(seed).values():
            verify(target, payload)
        varied(target, seed)
    print("Exact frame contents and types passed for both seeds and extra cases.")


if __name__ == "__main__":
    main(sys.argv[1])
