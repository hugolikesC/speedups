"""Audit ordered clipped updates and test a bounded queue certificate."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    """Literal replay with separate counting, rounding and ceiling arithmetic."""
    kind, cap, requests, rows = payload
    values = [start for key, start in requests]
    for row in rows:
        for i, (key, _) in enumerate(requests):
            if kind == "queues":
                service, data = row
                change = sum(byte == key for byte in data) - service
            elif kind == "exposure":
                bias, scale, mask = row
                whole, remainder = divmod(mask[key] * scale, 255)
                change = bias + whole + int(2 * remainder > 255)
            else:
                sign, text = row
                whole, remainder = divmod(len(text), key)
                change = sign * (whole + int(remainder != 0))
            values[i] = min(cap, max(0, values[i] + change))
    return tuple(values)


def screen(payload, depth=4, limit=64):
    """Certify a queue batch from bounded byte prefixes or abstain."""
    kind, cap, requests, rows = payload
    if kind != "queues":
        return None
    if not requests:
        return ()
    suffix = tuple(rows[i] for i in range(max(0, len(rows) - depth), len(rows)))
    solved = {}
    for key, _ in requests:
        if key in solved:
            continue
        low, high = 0, cap
        for service, data in suffix:
            size = min(limit, len(data))
            hits = data.count(key, 0, size)
            lo_delta = hits - service
            hi_delta = lo_delta + len(data) - size
            low = min(cap, max(0, low + lo_delta))
            high = min(cap, max(0, high + hi_delta))
        if low != high:
            return None
        solved[key] = low
    return tuple(solved[key] for key, _ in requests)


def exact(found, expected):
    return (type(found) is tuple and len(found) == len(expected)
            and all(type(x) is int for x in found) and found == expected)


def fail(name, label, payload, method):
    # Keep a reproducer and remove dispensable requests or rows on small jobs.
    def differs(case):
        result = method(case)
        return result is not None and not exact(result, reference(case))

    reduced = payload
    if len(payload[2]) + len(payload[3]) <= 96:
        for part in (2, 3):
            i = 0
            while i < len(reduced[part]):
                items = reduced[part]
                candidate = list(reduced)
                candidate[part] = items[:i] + items[i + 1:]
                if differs(tuple(candidate)):
                    reduced = tuple(candidate)
                else:
                    i += 1
    raise AssertionError((name, label, "expected", reference(reduced),
                          "got", method(reduced), "case", reduced))


def small_jobs():
    # Opposing, neutral, over-capacity and partial moves, from every start.
    menus = {
        "queues": ((0, b""), (3, b""), (1, b"\x00"), (1, b"\xff\xff"),
                   (0, b"\x00\x00\x00\xff"), (2, b"\xff\x00\xff\xff")),
        "exposure": ((-3, 0, b"\0\0"), (3, 0, b"\0\0"),
                     (-1, 2, b"\0\xff"), (-2, 4, b"\xff\0"),
                     (0, 1, b"\x7f\x80"), (-1, 1, b"\x80\x7f")),
        "wrap": ((-1, ""), (1, "a"), (-1, "a"), (1, "xyz"),
                 (-1, "xyz"), (1, "abcdefg")),
    }
    keys = {"queues": (0, 255), "exposure": (0, 1), "wrap": (1, 3)}
    for kind, menu in menus.items():
        for cap in (1, 2, 3):
            pairs = tuple((k, v) for v in range(cap + 1) for k in keys[kind])
            requests = pairs + pairs[:1]
            yield "no requests", (kind, cap, (), menu)
            for length in range(5 if kind == "queues" else 4):
                for rows in product(menu, repeat=length):
                    yield "exhaustive", (kind, cap, requests, rows)
            for row in menu:
                yield "one request", (kind, cap, pairs[-1:], (row,) * 11)


def transitions():
    # Force the probe frontier to move while the exact queue scan is in progress.
    for q in (1, 2, 4, 7):
        requests = ((5, 0), (231, 4), (5, 6), (231, 4), (8, 7), (8, 1), (5, 0))[:q]
        for length in (63, 64, 65, 127, 128, 129, 511, 512, 513):
            for distance in (4 * q - 1, 4 * q, 4 * q + 1):
                rows = ((0, b"\xe7"), (7, b""), (length, bytes([5]) * length))
                rows += ((0, b""),) * (distance - 1) + ((0, b"\x05\xe7"),)
                job = ("queues", 7, requests, rows)
                yield "delayed drain", job
                yield "request reversal", ("queues", 7, requests[::-1], rows)

    # Few distinct keys and many requests can turn on palette preparation.
    for scale in (0, 1, 2, 63, 64, 65, 255, 256, 10**40 + 1):
        cap = 10**45
        mask = bytes(range(256))
        rows = tuple((-max(1, scale // 2), scale, mask[i:] + mask[:i])
                     for i in range(64))
        req = tuple((i, (i % 3) * (cap // 2)) for i in range(256))
        yield "exposure palette", ("exposure", cap, req + req[:1], rows)
        yield "exposure duplicates", ("exposure", cap, req[:1] * 24, rows)

    for width in (1, 2, 10**60):
        requests = ((width, 0), (2, 4), (3, 2), (width, 5), (2, 4))
        for count in (7, 8, 9, 19, 20, 21, 42):
            rows = ((1, "abcdefghi"),) * 10 + ((-1, "x"),) * count
            yield "panel changes", ("wrap", 5, requests, rows)
            yield "panel empty rows", ("wrap", 5, requests, rows + ((-1, ""),) * 9)

    for seed in (1, 2):
        rng = Random(seed)
        for i in range(45):
            cap = rng.choice((1, 2, 7, 31, 10**20))
            req = tuple((rng.randrange(4), rng.randrange(cap + 1))
                        for _ in range(1 + i % 8))
            rows = []
            for _ in range(10 + i):
                length = rng.choice((0, 1, 3, 63, 64, 65, 128))
                bag = bytes(rng.randrange(4) for _ in range(length))
                rows.append((rng.randrange(1 + length // 2), bag))
            yield "mixed batches", ("queues", cap, req, tuple(rows))


def challenge(n, placement):
    # The first eight bytes can prove the final result through two later rows.
    requests = ((5, 0), (231, 6), (5, 7), (231, 6))
    hits = bytes([5, 231]) * 4
    fill = bytes(64 * n - len(hits))
    if placement == "early":
        data = hits + fill
    else:
        data = hits[1:] + fill + bytes([5 if placement == "late" else 0])
    rows = ((0, b""),) * (n - 3) + (
        (2, data), (0, bytes([5, 231]) * 5), (3, b""))
    return "queues", 7, requests, rows


def observe(method, job, expected):
    """Count indexed row reads and logical byte spans passed to count."""
    meter = [0, 0]

    class Batch(bytes):
        def count(self, value, start=0, end=None):
            a, b, _ = slice(start, end).indices(len(self))
            meter[1] += max(0, b - a)
            return super().count(value, a, b)

    class Rows(tuple):
        def __getitem__(self, index):
            meter[0] += 1
            return super().__getitem__(index)

    kind, cap, requests, rows = job
    tracked = Rows((service, Batch(data)) for service, data in rows)
    got = method((kind, cap, requests, tracked))
    assert exact(got, expected), ("instrumented", got, expected)
    return tuple(meter)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Provide the original source and improved source in order.")
    direct = load("original", sys.argv[1]).direct
    improved = load("candidate", sys.argv[2]).improved
    retained = []
    jobs = replies = certified = 0

    def check(label, job):
        nonlocal jobs, replies, certified
        expected = reference(job)
        results = []
        for method in (direct, improved, screen):
            got = method(job)
            if method is screen and got is None:
                continue
            if not exact(got, expected):
                fail(method.__name__, label, job, method)
            if method is screen and job[2]:
                certified += 1
            results.append(got)
        retained.append((expected, results))
        jobs += 1
        replies += len(expected)
        return expected

    for suite in (small_jobs, transitions):
        for label, job in suite():
            check(label, job)

    for n in (64, 256, 1024):
        early = challenge(n, "early")
        late = challenge(n, "late")
        removed = challenge(n, "removed")
        answer = check("early", early)
        assert check("late", late) == answer == (4, 4, 4, 4)
        assert check("removed", removed) == (3, 4, 4, 4)
        assert screen(late) is None and screen(removed) is None
        old = observe(improved, early, answer)
        guard = observe(screen, early, answer)
        assert old == (n + 6, 2 * (64 * n + 10)), old
        assert guard == (4, 148), guard
        print(n, "rows, indexed reads and byte spans", old, "guard", guard)

    for expected, results in retained:
        assert all(exact(answer, expected) for answer in results)
    print(jobs, "jobs,", replies, "ordered values,", certified,
          "nonempty queue certificates. All full and retained answers agree.")


if __name__ == "__main__":
    main()
