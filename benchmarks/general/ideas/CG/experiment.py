"""Stable filtered expansion of byte codes into ordered byte columns.

Data and drop are bytes. Tables are a nonempty tuple of 256-byte lookups.
"""

from dataclasses import dataclass
from typing import NamedTuple

ALPHABET = bytes(range(256))


@dataclass
class Counts:
    calls: int = 0
    read: int = 0
    emitted: int = 0
    separate: int = 0
    scratch: int = 0
    scratch_separate: int = 0
    lookup_args: int = 0
    deletion_args: int = 0
    set_items: int = 0
    compare_pairs_max: int = 0

    def movement(self):
        return self.read + self.emitted


def _map(src, table, drop, counts, scratch=False):
    dst = src.translate(table, drop)
    if counts is not None:
        counts.calls += 1
        counts.read += len(src)
        counts.emitted += len(dst)
        counts.deletion_args += len(drop)
        counts.lookup_args += table is not None
        if dst is not src:
            counts.separate += len(dst)
        if scratch:
            counts.scratch += len(dst)
            if dst is not src:
                counts.scratch_separate += len(dst)
    return dst


def direct(data, tables, drop, counts=None):
    """Apply the selection and one lookup per output column."""
    if not data or drop == ALPHABET:
        return (b"",) * len(tables)
    first = _map(data, tables[0], drop, counts)
    if not first:
        return (b"",) * len(tables)
    if len(first) == len(data):
        drop = b""
    return (first,) + tuple(_map(data, t, drop, counts) for t in tables[1:])


def staged(data, tables, drop, counts=None):
    """Filter original codes once and use them to produce each column."""
    if not drop or len(tables) == 1 or not data or drop == ALPHABET:
        return direct(data, tables, drop, counts)
    ids = _map(data, None, drop, counts, scratch=True)
    if not ids:
        return (b"",) * len(tables)
    return tuple(_map(ids, t, b"", counts) for t in tables)


class Plan(NamedTuple):
    tables: tuple[bytes, ...]
    drop: bytes
    key: int | None

    def apply(self, data, counts=None):
        if self.key is None:
            return staged(data, self.tables, self.drop, counts)
        if not data:
            return (b"",) * len(self.tables)
        index = _map(data, self.tables[self.key], self.drop, counts)
        if not index:
            return (b"",) * len(self.tables)
        return tuple(index if j == self.key else _map(index, t, b"", counts)
                     for j, t in enumerate(self.tables))


def prepare(tables, drop, counts=None):
    """Find a sufficient output column and rewrite the other lookup tables."""
    fallback = Plan(tables, drop, None)
    if not drop or drop == ALPHABET or len(tables) == 1:
        return fallback

    live = _map(ALPHABET, None, drop, counts)
    if not live:
        return Plan(tables, ALPHABET, None)
    best = 0
    for j, table in enumerate(tables):
        values = _map(live, table, b"", counts)
        cardinality = len(set(values))
        if counts is not None:
            counts.set_items += len(values)
        if cardinality > best:
            key, keys, best = j, values, cardinality
            if best == len(live):
                break

    # Pick one source representative per key. Aliases must agree everywhere.
    representatives = bytes.maketrans(keys, live)
    if counts is not None:
        counts.calls += 1
        counts.read += len(keys) + len(live)
        counts.emitted += len(representatives)
        counts.separate += len(representatives)
    result = list(tables)
    for j, table in enumerate(tables):
        if j == key:
            continue
        remapped = _map(representatives, table, b"", counts)
        if best < len(live):
            original = _map(live, table, b"", counts)
            decoded = _map(keys, remapped, b"", counts)
            if counts is not None:
                counts.compare_pairs_max += len(live)
            if original != decoded:
                return fallback
        result[j] = remapped
    return Plan(tuple(result), drop, key)


def expand(data, tables, drop, setup=None, run=None):
    """One-shot entry point. Skip discovery on short inputs."""
    # Successful discovery moves at least 512 bytes per field.
    # Avoid it when eliminating the ID stream could save at most that much.
    if len(data) <= len(tables) * len(ALPHABET):
        return staged(data, tables, drop, run)
    return prepare(tables, drop, setup).apply(data, run)


def reference(data, tables, drop):
    excluded = set(drop)
    return tuple(bytes(t[x] for x in data if x not in excluded) for t in tables)


def _tables(*fields):
    return tuple(bytes(f(x) for x in ALPHABET) for f in fields)


def examples():
    # A false-color ramp in a sprite atlas. Palette index 0 is transparent.
    ramp = _tables(lambda x: x // 4, lambda x: 255 - x, lambda x: x * x // 256)
    yield "sprite", (bytes(12) + bytes((1, 33, 129, 255))) * 1024, ramp, b"\0"
    yield "opaque", bytes(range(1, 129)) * 128, ramp, b"\0"

    # A folded search key, symbol class and radix bucket for ASCII indexing.
    def fold(x):
        return x + 32 if 65 <= x <= 90 else x

    text = _tables(lambda x: int(48 <= x <= 57), lambda x: fold(x) >> 3, fold)
    skip = bytes(x for x in ALPHABET if not (48 <= x <= 57 or 97 <= fold(x) <= 122))
    yield "text", b"A9......a0......" * 1024, text, skip

    # Warehouse exports omit inactive bins and remap vendor bin labels.
    bins = _tables(lambda x: x // 32, lambda x: (x + 73) % 256,
                   lambda x: x % 8, lambda x: (x >> 2) % 4)
    yield "bins", ALPHABET * 64, bins, ALPHABET[96:]

    # Three independent fields in a status byte. High bit means invalid.
    status = _tables(lambda x: (x >> 4) & 7, lambda x: (x >> 2) & 3, lambda x: x & 3)
    yield "sparse", (bytes((23,)) + bytes((128,)) * 15) * 1024, status, ALPHABET[128:]
    mostly_valid = ALPHABET[:128] * 127 + ALPHABET[:127] + b"\x80"
    yield "almost", mostly_valid, status, ALPHABET[128:]
    yield "dense", ALPHABET[:128] * 128, status, ALPHABET[128:]
    yield "tiny", bytes((1, 0, 0, 5)), ramp, b"\0"


def main():
    for name, data, tables, drop in examples():
        expected = reference(data, tables, drop)
        setup, run = Counts(), Counts()
        plan = prepare(tables, drop, setup)
        a, b = Counts(), Counts()
        cold, once = Counts(), Counts()
        if not (direct(data, tables, drop, a) == expected
                and staged(data, tables, drop, b) == expected
                and plan.apply(data, run) == expected
                and expand(data, tables, drop, cold, once) == expected):
            raise AssertionError(name)
        print(name, "n", len(data), "m", len(expected[0]), "k", len(tables),
              "key", plan.key, "one-shot setup/run", cold.movement(), once.movement())
        print("  setup", setup)
        for method, stats in (("direct", a), ("staged", b), ("plan", run)):
            print(" ", method, "read", stats.read, "emitted", stats.emitted,
                  "sum", stats.movement(), "scratch", stats.scratch,
                  "scratch_separate", stats.scratch_separate,
                  "separate", stats.separate, "calls", stats.calls,
                  "lookup_args", stats.lookup_args, "deletion_args", stats.deletion_args)


if __name__ == "__main__":
    main()
