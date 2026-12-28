"""Compare complete replies with a supplied local trial.py."""

import importlib.util
from itertools import product
from random import Random
import sys

from competitor import competitor, _unclipped


def load_target(path):
    spec = importlib.util.spec_from_file_location("trial_to_check", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            same(a, b)
    else:
        assert type(got) in (bytes, int) and got == expected


def check_job(target, payload, saved=None):
    wanted = target.direct(payload)
    answer = competitor(payload)
    same(answer, wanted)
    same(target.strong(payload), wanted)
    same(target.optimized(payload), wanted)
    if saved is not None:
        saved.append((answer, wanted))


def tiny(target):
    for kind, size, data in (("smooth", 255, b""), ("viewport", 256, b""),
                             ("stock", 0, (b"", b""))):
        for groups in ((), ((), ()), ((0, 0), (), (0,))):
            check_job(target, (kind, 0, size, data, groups))
    for seq in product((0, 1, 4), repeat=4):
        page = bytes(seq)
        for size in (1, 2, 4, 256):
            for x in (0, 256 - size):
                check_job(target, ("viewport", x, size, page, ((4, 0, 4),)))
        for size in (0, 1, 3, 7):
            for x in (0, size):
                check_job(target, ("stock", x, size, (page, page[::-1]), ((4,), (0, 4))))
    for val in (0, 1, 127, 128, 254, 255):
        for initial in (0, 255):
            check_job(target, ("smooth", initial, 255, bytes((val,)) * 1100,
                               ((1100, 12, 11), (25, 0, 37), (), (1100,))))


def stock_edges(target):
    # A changing, unclipped prefix with repeated and unsorted requests.
    incoming = bytes((3, 7, 6, 4)) * 256
    sales = bytes((5,)) * len(incoming)
    assert _unclipped(20, 64, incoming, sales) == bytes((18, 20, 21, 20)) * 256
    check_job(target, ("stock", 20, 64, (incoming, sales),
                       ((1024, 111, 900, 111, 0), (1024,), ())))
    # Check every pair of events in a small alphabet, including negative
    # unbounded values and sales that would hide an overflow at delivery.
    for cap in (0, 1, 4, 128, 240, 254, 255):
        for initial in (0, cap // 2, cap):
            for a, b, c, d in product((0, 1, 2, 15, 255), repeat=4):
                raw = _unclipped(initial, cap, bytes((a, c)), bytes((b, d)))
                if raw:
                    first = initial + a - b
                    assert 0 <= first <= initial + a <= cap
                    assert raw[0] == first
                    if len(raw) == 2:
                        assert 0 <= first + c - d <= first + c <= cap
                        assert raw[1] == first + c - d
    for cap in (0, 3, 240, 255, 256, 10**20):
        for at in (0, 400, 898):
            for add, take, x in ((0, 1, 0), (1, 1, cap), (255, 0, cap // 2)):
                incoming = bytearray(900)
                sales = bytearray(900)
                incoming[at], sales[at] = add, take
                check_job(target, ("stock", x, cap, (bytes(incoming), bytes(sales)),
                                   ((900, 0, 511, 900), (), (64, 512))))


def randomized(target, seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    for n in (1, 11, 12, 13, 31, 32, 33, 511, 512, 513, 1100):
        for _ in range(5):
            page = bytes(pick(256) for _ in range(n))
            requests = ((n, 0, n), (), tuple(pick(n + 1) for _ in range(8)))
            check_job(target, ("smooth", pick(256), 255, page, requests))
            height = 1 + pick(256)
            check_job(target, ("viewport", pick(257 - height), height, page, requests))
            for cap, bound in ((1 + pick(255), 256), (200, 8), (500, 40)):
                streams = tuple(bytes(pick(bound) for _ in range(n)) for _ in range(2))
                check_job(target, ("stock", pick(cap + 1), cap, streams, requests))


def main(path):
    target = load_target(path)
    saved = []
    for seed in (1, 2):
        for payload in target.cases(seed).values():
            check_job(target, payload, saved)
            kind, initial, size, data, groups = payload
            if kind == "stock" and size < 256:
                end = max((t for group in groups for t in group), default=0)
                candidate = _unclipped(initial, size, data[0][:end], data[1][:end])
                prefix = target.direct((kind, initial, size, data, (tuple(range(1, end+1)),)))
                assert candidate == bytes(prefix[0][:len(candidate)])
                print("Seed", seed, "capacity", size, "certified from origin",
                      len(candidate), "of", end)
        randomized(target, seed)
    tiny(target)
    stock_edges(target)
    for reply, expected in reversed(saved):
        same(reply, expected)
    print("Passed both seeds, all four workloads, edge cases and saved replies.")


if __name__ == "__main__":
    main(sys.argv[1])
