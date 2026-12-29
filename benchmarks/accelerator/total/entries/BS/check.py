"""Differential checks including exact call bounds for both stages."""

from collections import Counter

from candidate import run


def _check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    first = Counter()
    second = Counter()

    def tracked_prepare(key):
        first[key] += 1
        return prepare(key)

    def tracked_finish(key):
        second[key] += 1
        return finish(key)

    got = run(tracked_prepare, tracked_finish, items)
    assert type(got) is tuple and len(got) == len(expected)
    for actual, wanted in zip(got, expected):
        assert type(actual) is type(wanted) and actual == wanted
    assert first <= Counter(items)
    assert second <= Counter(middle)
    return sum(first.values()), sum(second.values())


def _outcome(x):
    return (None, False, (), 0, (x, False))[x % 5]


def main():
    assert run(int, _outcome, ()) == ()
    assert run(int, _outcome, (b"1",))[0] is False
    assert run(int, _outcome, ("0", "1", "2", "3", "4")) == (None, False, (), 0, (4, False))
    for n in (0, 1, 7, 8, 9, 49):
        _check(tuple(str(i) for i in range(n)), int, _outcome)

    # Far-apart repeats, both complete cycles and a short last cycle.
    tile = tuple(range(-2046, 2047))
    for row in (tile * 3, tile * 2 + tile[:111]):
        assert _check(row, str, lambda x: (x,)) == (len(tile), len(tile))
    distinct = tuple(range(10013))
    assert _check(distinct, str, len) == (len(distinct), len(distinct))
    assert _check(distinct, lambda i: str(i % 1501).encode(), int) == (len(distinct), 1501)

    # A distant mismatch defeats a plausible period. Both ends still agree.
    damaged = list(tuple(range(13)) * 17)
    damaged[-4] = 9000
    assert _check(tuple(damaged), str, int) == (14, 14)

    # Nonperiodic duplicates followed by more collisions in the second stage.
    names = tuple(f"clip-{i}" for i in range(80))
    varied = names + names[::-1] + names[::2] + names[::-3]
    assert _check(varied, len, _outcome) == (80, 2)
    _check(varied[::-1], lambda word: word.encode(), lambda key: key[::-1])
    _check(tuple(range(600)) + (8, 2, 1) * 160, lambda x: x // 5, _outcome)
    _check((-1, -2, 1 << 160, -1, 3, -2) * 140, str, int)
    _check((b"9",) * 500, int, lambda x: ())

    # Just one repeated key at the anchor can trigger two unhelpful tables.
    almost = list(range(1000))
    almost[251] = almost[250]
    assert _check(tuple(almost), int, int) == (1000, 1000)

    # A unique anchor in a mostly periodic sequence can hide the repetition.
    hidden = [i % 17 for i in range(1000)]
    hidden[250] = -99
    _check(tuple(hidden), int, _outcome)

    # Maximum length, irregular within each repeated block, multiple-index gather.
    boundary = (b"red", b"ivory", b"x", b"red") * 32768
    assert _check(boundary, len, _outcome) == (3, 3)
    print("PASS ordered values, types, call bounds, distant repeats and boundary")


if __name__ == "__main__":
    main()
