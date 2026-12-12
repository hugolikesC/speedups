"""RangeGroups differential checks, including validation and snapshot behavior."""
from random import Random
from sys import hash_info
from types import MappingProxyType

if __package__:
    from .grouping import TooManyGroups, aggregate
    from .range_group import RangeGroups
else:
    from grouping import TooManyGroups, aggregate
    from range_group import RangeGroups


def _raises(error_type, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except error_type:
        return
    raise AssertionError(f"expected {error_type.__name__}")


def _compare(rows, index, field, left, right, limit, *, count_only=False):
    expected = aggregate(rows, range(left, right), "key", None if count_only else field, len(rows))
    if limit is not None and len(expected) > limit:
        _raises(TooManyGroups, index.aggregate, left, right, limit, count_only=count_only)
        return
    result = index.aggregate(left, right, limit, count_only=count_only)
    assert type(result) is list and result == expected
    for item, ref in zip(result, expected):
        assert type(item) is dict and list(item) == list(ref)
        assert type(item["key"]) is type(ref["key"])
        assert type(item["count"]) is int
        if field is not None and not count_only:
            assert type(item["sum"]) is int


def _windows():
    # The middle window sees the keys in a different order from the source.
    # A group present on both sides of a window can also have no hits inside.
    keys = (0, 1, 2, 3, 2, 3, 1, 0, 2, 1)
    rows = tuple({"key": k, "v": (i-5)*3} for i, k in enumerate(keys))
    for field in (None, "v", "key"):
        index = RangeGroups(iter(rows), "key", field)
        assert len(index) == len(rows)
        for left in range(len(rows)+1):
            for right in range(left, len(rows)+1):
                for cap in (None, 0, 1, 3, 4):
                    _compare(rows, index, field, left, right, cap)
                    _compare(rows, index, field, left, right, cap, count_only=True)
    assert RangeGroups(rows, "key").aggregate(2, 8) == [
        {"key": 2, "count": 2}, {"key": 3, "count": 2},
        {"key": 1, "count": 1}, {"key": 0, "count": 1},
    ]
    assert RangeGroups([], "key", "v").aggregate(0, 0, 0) == []
    many = tuple({"key": str(i), "v": -i} for i in range(257))
    index = RangeGroups(many, "key", "v")
    _compare(many, index, "v", 11, 13, 2)
    _compare(many, index, "v", 11, 13, 1)
    _compare(many, index, "v", 0, 257, 256)
    _compare(many, index, "v", 0, 257, None)


def _many_keys():
    # Short windows include duplicates and keys whose first global positions
    # appear in a different order. Probe both sides of the width threshold.
    size = 1024
    huge = 1 << 4096
    rows = tuple({"key": i, "v": -i} for i in range(size))
    tail = tuple({"key": k, "v": v} for k, v in (
        (944, huge), (1, 20), (944, 11-huge), (1, 41), (1, -61), (777, -7)))
    for field in (None, "v"):
        data = rows + tail
        index = RangeGroups(data, "key", field)
        for cap in (None, 0, 1, 2, 3, size):
            for start, stop in ((size, size+6), (size+1, size+4),
                                (size-2, size+2), (size+2, size+3)):
                _compare(data, index, field, start, stop, cap)
                _compare(data, index, field, start, stop, cap, count_only=True)
        for width in (size-1, size, size+1):
            _compare(data, index, field, 1, 1+width, None)
    for row in tail:
        row.clear()
    assert index.aggregate(size, size+6) == [
        {"key": 944, "count": 2, "sum": 11},
        {"key": 1, "count": 3, "sum": 0},
        {"key": 777, "count": 1, "sum": -7},
    ]


def _colliding_keys():
    # These integers all have Python hash zero. Expected order and sums
    # are checked directly, independently of the regular grouping code.
    p = hash_info.modulus
    keys = tuple(i*p for i in range(-128, 129))
    n = len(keys)
    rows = tuple({"key": k, "v": k+1} for k in keys+keys[::-1])
    index = RangeGroups(rows, "key", "v")
    for count_only in (False, True):
        for width in (23, n):
            expected = [{"key": k, "count": 2} for k in keys[-width:]]
            if not count_only:
                for item in expected:
                    item["sum"] = 2*(item["key"]+1)
            got = index.aggregate(n-width, n+width, width, count_only=count_only)
            assert got == expected and all(type(item["key"]) is int for item in got)
            _raises(TooManyGroups, index.aggregate, n-width, n+width, width-1,
                    count_only=count_only)


def _snapshot():
    huge = 1 << 8192
    first = {"key": False, "v": huge}
    second = {"key": True, "v": -huge}
    rows = [first, MappingProxyType(second), {"key": False, "v": -huge+7}]
    index = RangeGroups((row for row in rows), "key", "v")
    first.clear()
    second.update(key=False, v=0)
    rows.clear()
    result = index.aggregate(0, 3)
    assert result == [{"key": False, "count": 2, "sum": 7},
                      {"key": True, "count": 1, "sum": -huge}]
    assert result[0]["key"] is False and result[1]["key"] is True
    result[0]["count"] = 0
    result.pop()
    assert index.aggregate(0, 3)[0]["count"] == 2
    assert index.aggregate(1, 3, max_groups=2) == [
        {"key": True, "count": 1, "sum": -huge},
        {"key": False, "count": 1, "sum": -huge+7},
    ]


def _validation():
    class DerivedInt(int):
        pass

    for rows in (None, {}, "abc", b"abc", [None], [("key", 1)]):
        _raises(TypeError, RangeGroups, rows, "key")
    for key in (None, 2.0, [], object(), DerivedInt(1)):
        _raises(TypeError, RangeGroups, [{"key": key}], "key")
    for a, b in ((1, True), (False, 0), ("1", 1)):
        _raises(TypeError, RangeGroups, [{"key": a}, {"key": b}], "key")
    for val in (None, False, "3", 8.0, DerivedInt(2)):
        _raises(TypeError, RangeGroups, [{"key": 1, "v": val}], "key", "v")
    _raises(KeyError, RangeGroups, [{}], "key")
    _raises(KeyError, RangeGroups, [{"key": 1}], "key", "v")
    _raises(ValueError, RangeGroups, [], "")
    _raises(ValueError, RangeGroups, [], "key", "")
    _raises(TypeError, RangeGroups, [], 1)
    _raises(TypeError, RangeGroups, [], "key", False)

    index = RangeGroups([{"key": 1}], "key")
    for flag in (None, 0, 1, "true"):
        _raises(TypeError, index.aggregate, 0, 0, count_only=flag)
    _raises(TypeError, index.aggregate, 0, 1, None, True)
    for args in ((False, 1), (0, True), (0.0, 1), (None, 0), (0, 1, False),
                 (0, 0, "0"), (0, 0, 1.0)):
        _raises(TypeError, index.aggregate, *args)
    for args in ((-1, 0), (1, 0), (0, 2), (2, 2), (0, 0, -1)):
        _raises(ValueError, index.aggregate, *args)


def _random_differential():
    rng = Random(7403)
    keys = [(False, True), tuple(range(-10, 10)),
            ("", "x", "é", "e\u0301", "0", "🍐", "\x00"),
            tuple(i * hash_info.modulus for i in range(40))]
    for trial in range(100):
        n = rng.randrange(120)
        rows = tuple({"key": rng.choice(keys[trial % len(keys)]),
                      "v": rng.randrange(-2**100, 2**100)} for _ in range(n))
        for field in (None, "v"):
            index = RangeGroups(rows, "key", field)
            for _ in range(20):
                left, right = sorted((rng.randrange(n+1), rng.randrange(n+1)))
                limit = rng.choice((None, None, 0, 1, 3, 8, 40))
                _compare(rows, index, field, left, right, limit)


def run():
    if not __debug__:
        raise RuntimeError("range grouping tests require Python assertions")
    _windows()
    _many_keys()
    _colliding_keys()
    _snapshot()
    _validation()
    _random_differential()


if __name__ == "__main__":
    run()
    print("Range grouping checks passed")
