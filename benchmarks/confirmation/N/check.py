"""Validate each operation, then optionally record fresh-input baseline times."""

import argparse
import json
import sys
from time import perf_counter_ns

if __package__:
    from .cases import _INKS, cases
else:
    from cases import _INKS, cases


def _direct(fn, items, key):
    return [fn(x) for x in items], len(items)


def _reuse(fn, items, key):
    answers, cache = [], {}
    missing = object()
    for x in items:
        k = x if key is None else key(x)
        answer = cache.get(k, missing)
        if answer is missing:
            answer = fn(x)
            cache[k] = answer
        answers.append(answer)
    return answers, len(cache)


def _timecode(stamp):
    h, m, s = stamp.split(":")
    seconds, ms = s.split(",")
    return int(h) * 3600000 + int(m) * 60000 + int(seconds) * 1000 + int(ms)


def _image(image):
    magic, dimensions, limit, raster = image.split(b"\n", 3)
    w, h = map(int, dimensions.split())
    if magic != b"P5" or limit != b"255" or len(raster) != w * h or raster.count(b"\xff") != 16:
        raise AssertionError("invalid image or marker")
    return w, h


def _breaks(row):
    _, _, _, text, width = row
    if len(text) <= width:
        return (text,)
    candidates = []
    for i, char in enumerate(text):
        if char == " ":
            lines = text[:i], text[i + 1:]
            if max(map(len, lines)) <= width:
                cost = sum((width - len(line)) ** 2 for line in lines)
                candidates.append((cost, i, lines))
    return min(candidates)[2] if candidates else None


def _ink(rgb):
    return min(range(len(_INKS)), key=lambda i: sum(
        (x - y) ** 2 for x, y in zip(rgb, _INKS[i])))


def _validate(name, fn, make, key, reference):
    items, fresh = make(), make()
    n = len(items)
    if type(items) is not list or type(fresh) is not list or not 32 <= n <= 8192:
        raise AssertionError((name, "batch shape"))
    if items != fresh or len({id(x) for x in items + fresh}) != 2 * n:
        raise AssertionError((name, "item freshness"))
    if key is not None and any(x[3] is y[3] for x, y in zip(items, fresh)):
        raise AssertionError("caption strings must be fresh")
    expected = [reference(x) for x in items]
    direct, calls = _direct(fn, items, key)
    reused, distinct = _reuse(fn, fresh, key)
    if direct != expected or reused != expected or calls != n:
        raise AssertionError((name, "result mismatch"))
    if items != fresh:
        raise AssertionError((name, "input mutation"))
    del fresh
    if items != make():
        raise AssertionError((name, "input mutation"))
    if name == "n-cues":
        if distinct != n or any(a >= b for a, b in zip(expected, expected[1:])):
            raise AssertionError("expected strictly increasing cues")
    if name == "n-captions":
        for text, width in (("aa bb cc", 5), ("abcdef", 3), ("ocean", 5)):
            a = [0, 0, 20, text, width]
            b = [1, 8, 30, text, width]
            if key(a) != key(b) or fn(a) != _breaks(a) or fn(b) != fn(a):
                raise AssertionError("caption tie, fit or key failure")
    if name == "n-palette" and fn((218, 221, 228)) != 1:
        raise AssertionError("earlier ink should win the tie")
    stats = dict(items=n, distinct_keys=distinct, distinct_answers=len(set(expected)),
                 none_answers=expected.count(None))
    if name == "n-thumbnails":
        stats["payload_bytes"] = sum(map(len, items))
    return stats, expected


def _measure(fn, make, key, expected, stats):
    # One discarded pair, then nine rounds. Never reuse a previously hashed item.
    times = {"direct_ns": [], "reuse_ns": [], "factory_ns": []}
    order = [("direct_ns", _direct, "items"), ("reuse_ns", _reuse, "distinct_keys")]
    for trial in range(10):
        order.reverse()
        for label, run, count_field in order:
            start = perf_counter_ns()
            items = make()
            ready = perf_counter_ns()
            answers, count = run(fn, items, key)
            end = perf_counter_ns()
            if count != stats[count_field] or answers != expected:
                raise AssertionError((label, "timed result mismatch"))
            if trial:
                times[label].append(end - ready)
                times["factory_ns"].append(ready - start)
            del items, answers
    stats.update(times)


def check(seed, measure=False):
    references = {"n-cues": _timecode, "n-thumbnails": _image,
                  "n-captions": _breaks, "n-palette": _ink}
    entries = cases(seed)
    if type(entries) is not list or [entry[0] for entry in entries] != list(references):
        raise AssertionError("expected four named batches")
    results = {}
    for name, fn, make, key in entries:
        stats, expected = _validate(name, fn, make, key, references[name])
        if measure:
            _measure(fn, make, key, expected, stats)
        results[name] = stats
    return {"seed": seed, "python": sys.version.split()[0], "cases": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--measure", action="store_true", help="add baseline times in nanoseconds")
    args = parser.parse_args()
    print(json.dumps(check(args.seed, args.measure), indent=2))
