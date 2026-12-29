"""Check the two reductions, exact restoration and callback budgets."""

from collections import Counter

from candidate import run


class Slip(tuple):
    __slots__ = ()
    __hash__ = None


def checked(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_budget = Counter(items)
    finish_budget = Counter(middle)

    def start(x):
        assert raw_budget[x] > 0
        raw_budget[x] -= 1
        return prepare(x)

    def end(y):
        assert finish_budget[y] > 0
        finish_budget[y] -= 1
        return finish(y)

    answer = run(start, end, items)
    assert type(answer) is tuple and len(answer) == len(expected)
    for actual, wanted in zip(answer, expected):
        assert type(actual) is type(wanted) and actual == wanted
    return raw_budget, finish_budget


def periods():
    for n in range(2, 49):
        inputs = tuple(range(n))
        for period in range(1, n):
            seen = []

            def emit(value):
                seen.append(value)
                return value

            expected = tuple(i % period for i in inputs)
            assert run(lambda i: i % period, emit, inputs) == expected
            assert len(seen) == period


def main():
    identity = lambda x: x
    assert run(lambda x: x // 3, str, (6, 7, 10, 6)) == ("2", "2", "3", "2")
    checked((), identity, identity)
    checked((b"map",), bytes.upper, len)
    checked(tuple(range(4099)), lambda x: x * 13, str)
    checked(("blue", "green", "blue", "yellow") * 701, len, str)
    checked((b"ab", b"Ab", b"abc", b"aB") * 300, bytes.lower, bytes.upper)
    checked(tuple(i if i % 5 == 0 else -1 for i in range(509)), str, len)
    checked(tuple(range(2029)), lambda i: i // 13, lambda x: Slip((str(x), x)))
    checked((-1, -2, 0, 1) * 73, identity, lambda x: (None, False, (), 0)[x + 2])
    checked(("x",) * 51, str.upper, lambda key: False)
    checked(tuple(range(43)), lambda i: b"", lambda key: None)
    checked(tuple(range(55)), lambda i: str(i % 4), lambda key: ())
    checked((0, 1, 2, 3, 4) * 50 + (0, 1), lambda i: i % 2, str)

    # A repeated tile may have internal duplicates or a nearly invisible defect.
    cycle = (7, 5, 5, 2, 5)
    checked(cycle * 101 + (7, 5), identity, str)
    damaged = list(cycle * 101)
    damaged[264] = 10**40
    checked(tuple(damaged), identity, str)
    periods()

    # A counterexample with all the repeats outside the sparse ruler.
    def hidden(i):
        return i if i < 100 or i % 100 == 0 or i == 9999 else -1

    _, remaining = checked(tuple(range(10_000)), hidden, str)
    assert remaining[-1] == 0

    # Both levels can have a cycle, including a final incomplete cycle.
    big = tuple(range(31)) * 4228 + (0, 1, 2, 3)
    assert len(big) == 131_072
    left, right = checked(big, lambda i: i % 3, str)
    assert sum(left.values()) == len(big) - 31
    assert sum(right.values()) == len(big) - 3
    # A broken last repetition requires an ordered gather at maximum length.
    checked(big[:-1] + (133,), lambda i: i % 7, str)
    print("PASS exact outputs and call bounds, all small periods, hidden repeats and maximum length")


if __name__ == "__main__":
    main()
