"""Check batch answers and bound the cost of projecting wide settings."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    name, rows, requests = payload
    replies = []
    for controls, n in requests:
        reply = []
        for i in range(n):
            group, value = rows[i]
            setting = controls[group]
            if name == "count":
                answer = sum(byte == setting for byte in value)
            elif name == "pack":
                cartons = value // setting
                answer = cartons, value - setting * cartons
            elif name == "title":
                answer = value
                if len(value) > setting:
                    answer = "".join(value[j] if j + 3 < setting else "."
                                     for j in range(setting))
            else:
                raise ValueError(name)
            reply.append(answer)
        replies.append(tuple(reply))
    return tuple(replies)


def buckets(payload):
    """Group positive lengths with the same highest set bit."""
    name, rows, requests = payload
    groups = {}
    for i, (_, n) in enumerate(requests):
        if n:
            groups.setdefault(n.bit_length(), []).append(i)
    for positions in groups.values():
        jobs = tuple(requests[i] for i in positions)
        end = max(n for _, n in jobs)
        yield positions, (name, rows[:end], jobs)


def partitioned(run, payload):
    out = [()] * len(payload[2])
    for positions, part in buckets(payload):
        values = run(part)
        if type(values) is not tuple:
            raise AssertionError("wrong outer reply type")
        for i, value in zip(positions, values, strict=True):
            out[i] = value
    return tuple(out)


def projection(payload):
    """Count rows remapped and control entries emitted by the compaction rule."""
    _, rows, requests = payload
    end = max((n for _, n in requests), default=0)
    if not any(n and len(settings) > end for settings, n in requests):
        return 0, 0
    represented = len({g for g, _ in rows[:end]})
    return end, represented * sum(n > 0 for _, n in requests)


def wide(n):
    # An event monitor has two controls per family. This view uses the odd
    # controls. Only three immutable configurations back the whole batch.
    rows = tuple((2 * i + 1, bytes((i % 256, i % 256, (i + 1) % 256)))
                 for i in reversed(range(n)))
    profiles = []
    for mode in range(3):
        code = ((n - 1) + (mode == 2)) % 256
        profiles.append(tuple((i + mode) % 256 for i in range(2 * n - 1)) + (code,))
    jobs = tuple((profiles[i % 3], 1) for i in range(n)) + ((profiles[0], n),)
    return "count", rows, jobs


def short_cases():
    # All three-row group assignments and all ordered pairs of requests.
    for op, values, choices in (
        ("pack", (1, 43, 1 << 91), (1, 7)),
        ("title", ("", "abc", "Linen lamp"), (3, 10)),
        ("count", (b"", b"\xff\0", b"\0\0\xff"), (0, 255)),
    ):
        queries = tuple((pair, n) for pair in product(choices, repeat=2) for n in range(4))
        for groups in product(range(2), repeat=3):
            rows = tuple(zip(groups, values))
            for requests in product(queries, repeat=2):
                yield op, rows, requests


def edges():
    yield "pack", (), ()
    yield "title", (), (((), 0), ((), 0))
    yield "count", ((3, b""),), (((0, 0, 0, 255), 0),)
    yield "pack", ((7, 1 << 180),), (((1,) * 7 + (1 << 94,), 1),)
    yield "title", ((0, "A..."), (0, "Title")), (((3,), 1), ((3,), 2), ((1 << 90,), 2))
    yield "count", ((0, bytes(range(256)) * 2 + b"\xff"),), tuple(
        ((code,), 1) for code in reversed(range(256)))

    # At row indices 0, 4 and 8 the live code count drops from 17 to 16
    # to 15. At 17 codes, length 16 is exactly the histogram threshold.
    lengths = (15, 16, 0, 256, 17, 18, 1, 64, 18, 80, 257, 4, 33, 3)
    rows = tuple((int(i == 12), bytes((j * 7 + i) % 19 for j in range(size)))
                 for i, size in enumerate(lengths))
    jobs = [((j, 255), n) for j, n in enumerate((14,) + (13,) * 14 + (8, 4))]
    jobs.extend([((5, 9), 2), ((7, 8), 5), ((0, 255), 1), ((4, 0), 0)])
    yield "count", rows, tuple(reversed(jobs))

    # Multiple median bands. Renaming all groups preserves each reply.
    sizes = tuple(1 << j for j in range(6) for _ in range(32 >> j)) + (64,)
    groups = (3, 0, 2, 1)
    rows = tuple((groups[i % 4], bytes((i, 2 * i, 255, 0)) * 7) for i in range(64))
    profiles = tuple((tuple((j * (g + 1)) % 256 for g in range(4)), sizes[j])
                     for j in range(64))
    profiles = profiles[::2] + profiles[1::2] + (profiles[0], (profiles[-1][0], 3))
    original = "count", rows, profiles
    yield original
    ids = (7, 84, 0, 73)
    renamed = tuple((ids[g], value) for g, value in rows)
    requests = []
    for settings, n in profiles:
        panel = [0] * 85
        for g, dest in enumerate(ids):
            panel[dest] = settings[g]
        requests.append((tuple(panel), n))
    sparse = "count", renamed, tuple(requests)
    assert reference(original) == reference(sparse)
    yield sparse


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def main():
    _, original, target = sys.argv
    direct = load("original", original).direct
    improved = load("candidate", target).improved
    retained = []
    cells = requests = 0

    def test(payload):
        nonlocal cells, requests
        expected = reference(payload)
        results = direct(payload), improved(payload), partitioned(improved, payload)
        for name, result in zip(("direct", "improved", "partitioned"), results):
            if not exact(result, expected):
                raise AssertionError((name, payload, expected, result))
        retained.append((expected, results))
        requests += len(expected)
        cells += sum(map(len, expected))

    for payload in short_cases():
        test(payload)
    print("exhaustive batches", len(retained))
    for payload in edges():
        test(payload)
    for n in (32, 128, 512):
        payload = wide(n)
        test(payload)
        plain_rows, plain_slots = projection(payload)
        split = [projection(part) for _, part in buckets(payload)]
        split_rows, split_slots = map(sum, zip(*split))
        assert (plain_rows, plain_slots) == (n, n * (n + 1))
        assert (split_rows, split_slots) == (n + 1, 2 * n)
        print("groups", n, "returned cells", 2 * n, "projection slots", plain_slots,
              "to", split_slots, "remapped rows", plain_rows, "to", split_rows)
    for index, (expected, results) in enumerate(retained):
        if not all(exact(result, expected) for result in results):
            raise AssertionError(("retained answer changed", index))
    print("PASS", len(retained), "batches", requests, "replies", cells,
          "cells per method, including retained answer checks")


if __name__ == "__main__":
    main()
