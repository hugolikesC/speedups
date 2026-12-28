"""Exhaustive small truth tables plus masked changes and empty inputs."""

from itertools import product

from experiment import Gates, compare


def main():
    # Rows enumerate every possible combination of two unary Boolean
    # functions and one binary function of the same two source bits.
    rows = tuple(product(range(4), range(4), range(16)))
    rules = (
        ((0,), lambda r, s: bool(r[0] & (1 << s[0]))),
        ((1,), lambda r, s: bool(r[1] & (1 << s[1]))),
        ((0, 1), lambda r, s: bool(r[2] & (1 << (s[0] + 2 * s[1])))),
    )
    edits = tuple(product(range(2), repeat=2))
    for path in product(edits, repeat=3):
        compare(rows, (0, 0), rules, path)
    compare((), (0, 0), rules, edits)
    compare(rows, (0, 0), (), edits)
    compare(rows, (0, 0), (((), lambda r, s: r[0] > 0),), edits)

    # The first false check masks a second failure until it recovers.
    gate = Gates(((1, 1, 15),), (0, 0), rules)
    initial = gate.result
    assert gate.change(0, 1) == b"\0"
    assert gate.change(1, 1) == b"\0"
    assert gate.change(0, 0) == b"\0"
    assert gate.change(1, 0) == initial == b"\1"
    print("ok")


if __name__ == "__main__":
    main()
