"""Deterministic differential and boundary tests for Cascade grouping."""
from random import Random
from sys import hash_info
from types import MappingProxyType

if __package__:
    from .grouping import TooManyGroups, aggregate
else:
    from grouping import TooManyGroups, aggregate


def _reference(rows, indices, group_by, sum_field):
    # Independent linear lookup keeps the expected order explicit.
    output = []
    for index in indices:
        row = rows[index]
        key = row[group_by]
        for group in output:
            if group["key"] == key:
                break
        else:
            group = {"key": key, "count": 0}
            if sum_field is not None:
                group["sum"] = 0
            output.append(group)
        group["count"] += 1
        if sum_field is not None:
            group["sum"] += row[sum_field]
    return output


def _check(rows, indices, key_field, sum_field, limit):
    expected = _reference(rows, indices, key_field, sum_field)
    try:
        result = aggregate(rows, iter(indices), key_field, sum_field, limit)
    except TooManyGroups:
        assert len(expected) > limit
        return
    assert len(expected) <= limit
    assert type(result) is list and result == expected
    for group, ref in zip(result, expected):
        assert type(group) is dict and list(group) == list(ref)
        assert type(group["key"]) is type(ref["key"])
        assert type(group["count"]) is int
        if sum_field is not None:
            assert type(group["sum"]) is int


def _limits():
    rows = tuple({"key": i, "value": -i} for i in range(257))
    for field in (None, "value"):
        _check((), (), "key", field, 0)
        _check(rows, (), "key", field, 0)
        _check(rows, (0,), "key", field, 0)
        _check(rows, tuple(reversed(range(256))) + (0, 255), "key", field, 256)

        def until_overflow():
            yield from range(256)
            yield 0
            yield 256
            raise AssertionError("consumed indices after the first excess key")

        stream = until_overflow()
        try:
            aggregate(rows, stream, "key", field, 256)
        except TooManyGroups as exc:
            assert isinstance(exc, ValueError)
        else:
            raise AssertionError("accepted group 257 at limit 256")


def _examples():
    huge = 1 << 2048
    rows = tuple(MappingProxyType({"key": key, "value": value})
                 for key, value in (("b", huge), ("", 0), ("b", -huge+5),
                                    ("a", -2*huge), ("", 7)))
    result = aggregate(rows, (i for i in (3, 2, 0, 4, 1, 4)), "key", "value", 3)
    assert result == [{"key": "a", "count": 1, "sum": -2*huge},
                      {"key": "b", "count": 2, "sum": 5},
                      {"key": "", "count": 3, "sum": 14}]
    result[0]["count"] = 0
    _check(rows, (3, 2, 0, 4, 1, 4), "key", "value", 3)
    for values in ((False, True), (-1, -2, 0, hash_info.modulus, 2*hash_info.modulus),
                   ("café", "cafe\u0301", "☃", "", "\x00")):
        rows = tuple({"key": key, "": i} for i, key in enumerate(values))
        matches = tuple(reversed(range(len(rows)))) * 3
        for field in (None, ""):
            _check(rows, matches, "key", field, len(rows))
        _check(rows, matches, "key", None, len(rows)-1)


def _large_keys():
    # Include the first non-small key after ordinary inserts and lookups,
    # then repeat all keys after conversion activates. Integer signs matter.
    p = hash_info.modulus
    b = 1 << (p.bit_length()-1)
    keys = (0, 1, -1, -2, b-1, 0, b, -b, 1, 2**4096, -2**4096)
    keys += tuple(i*p for i in range(-48, 49))
    rows = tuple({"key": k, "v": index-37} for index, k in enumerate(keys))
    ids = tuple(range(len(rows)))
    capacity = len(set(keys))
    for field in (None, "v", "key"):
        _check(rows, ids+ids, "key", field, capacity)
        _check(rows, ids[::-1]+ids, "key", field, capacity)
        _check(rows, ids, "key", field, capacity-1)


def _random_differential():
    rng = Random(1847)
    pools = ((False, True), tuple(range(-15, 16)), tuple(map(str, range(40))))
    for trial in range(600):
        keys = pools[trial % len(pools)]
        rows = tuple({"key": rng.choice(keys), "amount": rng.randrange(-2**96, 2**96)}
                     for _ in range(rng.randrange(70)))
        snapshot = tuple(row.copy() for row in rows)
        if rows:
            matches = [rng.randrange(len(rows)) for _ in range(rng.randrange(100))]
        else:
            matches = []
        limit = rng.choice((0, 1, 2, 5, 17, 256))
        for field in (None, "amount"):
            _check(rows, matches, "key", field, limit)
        if trial % 3 == 1:
            _check(rows, matches, "key", "key", 256)
        assert rows == snapshot


def run():
    if not __debug__:
        raise RuntimeError("grouping tests require Python assertions")
    _limits()
    _examples()
    _large_keys()
    _random_differential()


if __name__ == "__main__":
    run()
    print("Grouping checks passed")
