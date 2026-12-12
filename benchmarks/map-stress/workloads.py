"""Synthetic, finite, contract-valid stress cases. Build new items on every call."""

from math import isqrt
from operator import itemgetter
from random import Random
from sys import hash_info
from typing import NamedTuple, Callable

P = hash_info.modulus
SMALL = 1 << 1023


class Case(NamedTuple):
    name: str
    fn: Callable
    make: Callable
    key: Callable | None = None


def root_input(i):
    return SMALL + (i << 540)


def bounded(x):
    return isqrt(x) if x.bit_length() <= 4096 else None


def periodic(seed, shuffle):
    ids = list(range(257)) * 16
    if shuffle:
        Random(seed).shuffle(ids)
    return [root_input(i) for i in ids]


def stratified(seed, kind):
    # The public map-limits pattern has 8 blocks of 512 after the pilot.
    items = [root_input(i) for i in range(64)]
    huge = 1 << 32767
    tail = []
    for i in range(64, 4160):
        sampled = (i - 64) % 512 >= 448
        if kind == "reverse":
            tail.append(root_input(0) if sampled else huge + i)
        else:
            tail.append(root_input(i if sampled else 0))
    if kind == "shuffle":
        Random(seed).shuffle(tail)
    return items + tail


def shopping(seed):
    rng = Random(seed)
    return ([[root_input(i)] for i in range(64)] +
            [list(rng.randbytes(192)) for _ in range(832)])


def crowded(n, stride):
    # For stride=3 exactly one third share a hash, others have distinct hashes.
    return [root_input(i * P if i % stride == 0 else i) for i in range(n)]


def runs(multiplier):
    # A heavy pilot followed by runs of inputs rejected by a cheap size test.
    items = [root_input(0) for _ in range(16)]
    for i in range(1, 385):
        items.extend([(1 << 4096) + i * multiplier] * 12)
    return items


def isolated(multiplier):
    # Follow-up to the run-width stress. No duplicated tail keys.
    tail = [(1 << 4096) + (i * multiplier if i % 3 == 0 else i) for i in range(1, 1537)]
    return [root_input(0) for _ in range(16)] + tail


def cases(seed):
    yield Case("cheap_unique", abs, lambda: list(range(-8192, 0)))
    yield Case("period_257", isqrt, lambda: periodic(seed, False))
    yield Case("shuffled_257", isqrt, lambda: periodic(seed, True))
    yield Case("by_field", lambda row: isqrt(row[0]),
               lambda: [[root_input(i % 16), i] for i in range(4096)], itemgetter(0))
    yield Case("hidden", isqrt, lambda: stratified(seed, "hidden"))
    yield Case("same_shuffled", isqrt, lambda: stratified(seed, "shuffle"))
    yield Case("wide_64", int.bit_length, lambda: [(1 << 262143) + i for i in range(64)])
    yield Case("reverse_skew", bounded, lambda: stratified(seed, "reverse"))
    yield Case("sorted_key", lambda row: isqrt(sum(row)), lambda: shopping(seed),
               lambda row: tuple(sorted(row)))
    yield Case("all_collide", isqrt, lambda: crowded(768, 1))
    for n in (768, 1536, 3072):
        yield Case(f"third_{n}", isqrt, lambda n=n: crowded(n, 3))
    yield Case("runs_plain", bounded, lambda: runs(1))
    yield Case("runs_collide", bounded, lambda: runs(P))
    yield Case("isolated_plain", bounded, lambda: isolated(1))
    yield Case("isolated_third", bounded, lambda: isolated(P))


QUICK = {"period_257", "by_field", "hidden", "wide_64", "sorted_key", "third_768", "runs_collide"}
