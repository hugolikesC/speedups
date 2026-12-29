"""Exercise valid and deliberately broken synthetic two-stage strategies without clocks."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probes import CASES, FAILURES, probe


def direct(prepare, finish, items):
    result = tuple(map(finish, map(prepare, items)))
    if len(result) != len(items):
        raise RuntimeError("short map")
    return result


def memo(call):
    cache = {}

    def wrapped(item):
        kind = type(item)
        if kind is not int and kind is not str and kind is not bytes:
            return call(item)
        key = (kind, item)
        if key not in cache:
            if len(cache) == 4096:
                cache.clear()
            cache[key] = call(item)
        return cache[key]
    return wrapped


def whole(prepare, finish, items):
    tail = memo(finish)
    return direct(memo(lambda x: tail(prepare(x))), lambda x: x, items)


def separate(prepare, finish, items):
    return direct(memo(prepare), memo(finish), items)


def two_pass(prepare, finish, items):
    return tuple(map(finish, tuple(map(prepare, items))))


def loose(prepare, finish, items):
    table = {}
    output = []
    for item in items:
        mid = prepare(item)
        if mid not in table:
            table[mid] = finish(mid)
        output.append(table[mid])
    return tuple(output)


def keep_going(prepare, finish, items):
    try:
        return direct(prepare, finish, items)
    except KeyError:
        prepare(items[0])
        raise


def peek(prepare, finish, items):
    for x in items:
        try:
            hash(x)
        except Exception:
            pass
    return direct(prepare, finish, items)


def extra(prepare, finish, items):
    result = direct(prepare, finish, items)
    if items:
        prepare(items[-1])
    return result


def checked(run):
    report = probe(run)
    assert tuple(report) == CASES and len(set(CASES)) == len(CASES)
    assert all(v is None or v in FAILURES for v in report.values())
    assert json.loads(json.dumps(report, allow_nan=False)) == report
    return report


def main():
    if not __debug__:
        raise SystemExit("enable assertions")
    for run in (direct, separate, whole):
        assert checked(run) == dict.fromkeys(CASES), run.__name__
    assert checked(two_pass)["projection"] == "order"
    assert checked(peek)["ineligible-input"] == "touched"
    bad = checked(loose)
    assert bad["ineligible-projection"] == "touched"
    assert bad["numeric"] == "order"
    bad = checked(keep_going)
    assert bad["prepare-key"] == bad["finish-key"] == "continued"
    bad = checked(lambda p, f, xs: tuple(map(f, map(p, xs))))
    assert all(bad[k] == "error" for k in CASES if "stop-" in k)
    assert checked(lambda p, f, xs: list(direct(p, f, xs)))["empty"] == "container"
    assert checked(lambda p, f, xs: direct(p, f, xs)[:-1])["singleton"] == "length"
    assert checked(lambda p, f, xs: direct(p, f, xs)[::-1])["short"] == "value"
    bad = checked(lambda p, f, xs: tuple(True if type(v) is int else v for v in direct(p, f, xs)))
    assert bad["short"] == "type"
    assert checked(extra)["singleton"] == "extra"
    assert checked(lambda p, f, xs: 1 // 0)["empty"] == "raised"
    assert checked(lambda p, f, xs: p(object()))["empty"] == "foreign"
    print("Verified", len(CASES), "cases with direct, caching and defective strategies.")


if __name__ == "__main__":
    main()
