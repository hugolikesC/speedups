"""Generated checks for the one-pass selector. Run python3 -B check.py."""
from dataclasses import dataclass, field
from random import Random
from unittest.mock import patch

if __package__:
    from . import candidate
else:
    import candidate


@dataclass(frozen=True)
class Token:
    code: int
    position: int = field(compare=False)

    def __hash__(self):
        return 1  # All unequal codes collide.


class Clock:
    """A test clock. Only real callback invocations advance it."""

    def __init__(self):
        self.ticks = 0

    def __call__(self):
        return self.ticks


def check(codes, projected=False, cost=None, failure=None):
    # Give every position a distinct identity, even for equal keys.
    tokens = [Token(c, i) for i, c in enumerate(codes)]
    rows = [[t, [t.position]] for t in tokens] if projected else tokens
    saved = [[t, [t.position]] for t in tokens] if projected else tokens.copy()
    seen, reads = [], []
    clock = Clock()

    def project(row):
        reads.append(row[0].position)
        return row[0]

    def answer(c):
        return None if c == 0 else (c, c * c)

    def fn(item):
        token = item[0] if projected else item
        i = token.position
        assert item is rows[i] and token is tokens[i]
        assert not seen or seen[-1] < i
        seen.append(i)
        if cost is not None:
            clock.ticks += cost
        if failure and i == failure[0]:
            raise failure[1]
        return answer(token.code)

    def invoke():
        return candidate.run(fn, rows, project if projected else None)

    # Control only the module's local timer for deterministic path checks.
    try:
        if cost is None:
            result = invoke()
        else:
            with patch.object(candidate, "perf_counter_ns", clock):
                result = invoke()
    except Exception as exc:
        if not failure or exc is not failure[1]:
            raise
        assert seen[-1] == failure[0] and all(i <= failure[0] for i in reads)
    else:
        assert not failure
        values, calls = result
        assert type(values) is list and values == [answer(c) for c in codes]
        assert type(calls) is int and calls == len(seen)

    first = {}
    stop = failure[0] + 1 if failure else len(codes)
    for i, code in enumerate(codes[:stop]):
        first.setdefault(code, i)
    assert set(first.values()).issubset(seen)
    assert rows == saved
    return seen


def main():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    rng = Random(1234)
    for projected in (False, True):
        for n in (0, 1, 7, 15, 16, 17, 47, 48, 64, 127, 513, 1025):
            codes = [rng.randrange(19) for _ in range(n)]
            for cost in (None, 0, 250, 10_000):
                check(codes, projected, cost)

        repeated = list(range(8)) * 64
        assert len(check(repeated, projected, 0)) == len(repeated)
        assert len(check(repeated, projected, 10_000)) == 8
        assert len(check([0] * 512, projected, 250)) == 9

        # Repeats, a long unique stretch, then the same repeats again.
        mixed = repeated[:40] + list(range(100, 400)) + repeated[:172]
        visits = check(mixed, projected, 300)
        assert len(set(mixed)) < len(visits) < len(mixed)
        assert visits[-1] == len(mixed) - 1

        for pos in (0, 3, 8, 15, 40, 136, 511):
            codes = mixed.copy()
            codes[pos] = -1  # First and only occurrence of the failing key.
            for error in (KeyError, ValueError, StopIteration):
                for cost in (0, 300, 10_000):
                    check(codes, projected, cost, (pos, error("test")))

    # Equal numeric keys, aliases and non-reflexive keys follow dict rules.
    nan = float("nan")
    atoms = [True, 1, 1.0, 1+0j, -0.0, 0, False, nan, float("nan"), nan] * 20
    groups = {}
    expected = [groups.setdefault(x, i) for i, x in enumerate(atoms)]
    actual, calls = candidate.run(groups.__getitem__, atoms)
    assert actual == expected and len(groups) <= calls <= len(atoms)
    print("Passed direct, reuse, abandonment, collision, projection and error checks.")


if __name__ == "__main__":
    main()
