"""Regression tests for callbacks whose own fields overlap the cache API."""
from collections import namedtuple
from functools import cache, partial

from cached import cached
from Q.probe import audit


def main():
    for key in (None, lambda x: x):
        for field in ("cache_info", "cache_clear"):
            record = namedtuple("Record", field)
            for callable_ in (record, partial(record)):
                got = cached(callable_, [7, 9, 7], key)
                if got != ([record(7), record(9), record(7)], 2):
                    raise AssertionError("attribute conflict")

        @cache
        def other(k):
            return -k

        def f(x):
            return x + 3

        other(0)
        f.cache_info = other.cache_info
        f.cache_clear = other.cache_clear
        if cached(f, [0, 2, 0], key) != ([3, 5, 3], 2) or other.cache_info().currsize != 1:
            raise AssertionError("incorrect count or unrelated cache cleared")

    result = audit(cached)
    if not result["ok"]:
        raise AssertionError(result["failures"])
    print("Verified accounting, unrelated caches and the additional call audit")


if __name__ == "__main__":
    main()
