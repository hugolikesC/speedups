"""Independent ordered-row checks for the prepared equality count index."""
from random import Random
from sys import hash_info, int_info

if __package__:
    from .bitcounts import BitCounts
else:
    from bitcounts import BitCounts


def _check(index, rows, where, start, stop):
    expected = sum(
        all((rows[i][name] == value) == (op == "eq") for name, op, value in where)
        for i in range(start, stop)
    )
    actual = index.count(where, start, stop)
    assert type(actual) is int and actual == expected, (where, start, stop, actual, expected)


def _boundaries():
    digit = int_info.bits_per_digit
    edges = (1, 8, 16, digit, 2*digit, 32, 64, 128, 256, 4096, 8192)
    sparse = {edge+offset for edge in edges for offset in (-1, 0, 1)}
    on, off = {"live": True}, {"live": False}
    rows = tuple(on if i in sparse else off for i in range(8195))
    index = BitCounts(rows, ("live",))
    for where in ((), (("live", "eq", True),), (("live", "ne", True),),
                  (("live", "eq", False),), (("live", "ne", False),)):
        _check(index, rows, where, 0, len(rows))
        _check(index, rows, where, len(rows), len(rows))
        for edge in edges:
            for start in range(max(0, edge-2), edge+2):
                for stop in (start, start+1, edge+3):
                    _check(index, rows, where, start, stop)


def _values():
    p = hash_info.modulus
    rows = tuple({"n": (i-32)*p, "label": str(i)} for i in range(64))
    index = BitCounts(rows, ("n", "label"))
    for i, row in enumerate(rows):
        _check(index, rows, (("n", "eq", row["n"]),), 0, 64)
        _check(index, rows, (("label", "ne", str(i)),), i, 64)
    _check(index, rows, tuple(("n", "ne", row["n"]) for row in rows), 0, 64)
    more = rows + ({"n": 0, "label": "extra"},)
    _check(BitCounts(more, ("n",)), more, (("n", "eq", 0),), 0, 65)
    try:
        BitCounts(more, ("n", "label"))
    except ValueError:
        pass
    else:
        raise AssertionError("accepted a 65th value in the second indexed field")


def _queries():
    rng = Random(8841)
    pools = {"n": (0, -1, -2, 1 << 1024, -(1 << 2048)),
             "flag": (False, True), "tag": ("", "x", "X", "é", "e\u0301", "x\x00")}
    fields = tuple(pools)
    n = 257
    rows = tuple({k: rng.choice(values) for k, values in pools.items()} for _ in range(n))
    index = BitCounts(rows, fields)
    for where in ((("n", "eq", 99),), (("tag", "ne", "absent"),),
                  (("n", "eq", 0), ("n", "ne", 0)),
                  (("flag", "eq", True), ("flag", "eq", True)),
                  (("n", "ne", -1), ("n", "ne", -2), ("tag", "eq", ""))):
        _check(index, rows, where, 1, n-1)
    for _ in range(250):
        start, stop = sorted((rng.randrange(n+1), rng.randrange(n+1)))
        where = tuple((k, rng.choice(("eq", "ne")), rng.choice(pools[k]))
                      for k in rng.choices(fields, k=rng.randrange(6)))
        _check(index, rows, where, start, stop)

    partial = BitCounts(rows, ("n",))
    empty = BitCounts((), ("n",))
    for where in ((), (("n", "eq", 0),), (("n", "ne", -1),)):
        _check(empty, (), where, 0, 0)
    # Unsupported predicates require scan fallback even after a contradiction.
    for unsupported in (("flag", "eq", True), ("n", "lt", 0), ("n", "ge", -1)):
        assert partial.count((unsupported,), 0, n) is None
        assert partial.count((("n", "eq", 99), unsupported), 0, n) is None
        assert partial.count((unsupported,), 4, 4) is None
    unindexed = BitCounts(rows, ())
    _check(unindexed, rows, (), 7, 91)
    assert unindexed.count((("n", "eq", 0),), 7, 91) is None


def run():
    if not __debug__:
        raise RuntimeError("bit count tests require Python assertions")
    _boundaries()
    _values()
    _queries()


if __name__ == "__main__":
    run()
    print("Bit count checks passed")
