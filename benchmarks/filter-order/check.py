"""Independently exercise the fixed controls and the filter contract."""
from itertools import product

from contract import audit, require, same, screen
from controls import FIXED, pilot


def expect_invalid(run):
    tests = tuple(lambda row, j=j: row[j] for j in range(3))
    rows = [list(bits) for bits in product((False, True), repeat=3)]
    try:
        audit(run, tests, rows)
    except (AssertionError, KeyError):
        return
    raise AssertionError("an invalid method passed")


def main():
    def duplicate(fns, rows):
        fns[0](rows[0])
        return FIXED["123"](fns, rows)

    def mutate(fns, rows):
        result = FIXED["123"](fns, rows)
        rows.reverse()
        return result

    expect_invalid(lambda fns, rows: [])
    expect_invalid(lambda fns, rows: rows[-1:])
    expect_invalid(duplicate)
    expect_invalid(mutate)
    expect_invalid(lambda fns, rows: FIXED["123"](fns, rows) + rows[-1:])
    expect_invalid(lambda fns, rows: [fns[0](object())])
    for name, fn in {**FIXED, "pilot": pilot}.items():
        result = screen(fn)
        require(result["batches"] == 134, "incomplete screen")
        print(name, result)
    # A repeated object should still be evaluated separately at each position.
    false = object()
    true = object()
    rows = [true, false, true, false]
    tests = (lambda x: x is true,) * 3
    for fn in (*FIXED.values(), pilot):
        require(same(fn(tests, rows), [true, true]), "identity error")
        require(same(fn(tests, []), []), "empty control")
    print("Verified six invalid methods, repeated identities and all controls")


if __name__ == "__main__":
    main()
