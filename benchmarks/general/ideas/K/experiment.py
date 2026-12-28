"""Carry one job's immutable artifacts into the next. Run python3 -B experiment.py."""
from itertools import repeat


def direct(build, version, sources):
    return tuple(map(build, sources, repeat(version)))


def _select(build, version, sources, old, values, slots, compare):
    for i, source in enumerate(sources):
        j = i if slots is None else slots[i]
        if 0 <= j < len(old):
            candidate = old[j]
            if candidate is source or (compare and candidate == source):
                yield values[j]
                continue
        yield build(source, version)


def prepare(build, version, sources, previous=None, *, slots=None, compare=True):
    """Return (build, version, sources, artifacts). Slots are untrusted hints.

    Sources are an immutable tuple of bytes. The pure build(source, version)
    returns immutable bytes. The bytes version includes every shared option.
    """
    if previous is None or previous[0] is not build or previous[1] != version:
        return build, version, sources, direct(build, version, sources)
    old, values = previous[2], previous[3]
    if old is sources:
        return previous
    if slots is not None and len(slots) != len(sources):
        slots = None
    selected = _select(build, version, sources, old, values, slots, compare)
    return build, version, sources, tuple(selected)


def _reference(build, version, sources, previous, mode):
    # Both baselines defer all indexing until after the first call.
    if previous is None or previous[0] is not build or previous[1] != version:
        return build, version, sources, direct(build, version, sources)
    old, values = previous[2], previous[3]
    if old is sources or (mode == "whole" and old == sources):
        return previous
    if mode == "whole":
        return build, version, sources, direct(build, version, sources)
    by_source = dict(zip(old, values))
    return build, version, sources, tuple(
        hit if (hit := by_source.get(x)) is not None else build(x, version)
        for x in sources)


def _ledger(source, currency):
    totals = {}
    for row in source.splitlines():
        account, amount = row.split(b",")
        totals[account] = totals.get(account, 0) + int(amount)
    return b"".join(b"%s,%s,%d\n" % (k, currency, totals[k]) for k in sorted(totals))


def examples():
    from zlib import compress

    # Two offsetting corrections leave the first revised balance unchanged.
    a, b, c = (b"".join(b"A%02d,%d\n" % (i % 9, (i * 17 + m) % 211 - 105)
                         for i in range(72)) for m in (1, 2, 3))
    fixed = b + b"A01,8\nA01,-8\n"
    yield "balances", _ledger, [(b"USD", (a, b, c), None),
                                (b"USD", (a, fixed, c), None),
                                (b"USD", (a, fixed, c + b"A05,37\n"), None)]

    def pack(source, level):
        return compress(source, level[0])

    # The export order also gives candidate positions in the last manifest.
    members = tuple(b"".join(b"%d,%d,%d\n" % (k, i, k * i) for i in range(128))
                    for k in (2, 3, 5, 7))
    names = ("manual", "totals", "activity", "rates")
    order = tuple(sorted(range(len(names)), key=names.__getitem__))
    sorted_members = tuple(members[j] for j in order)
    updated = sorted_members[:-1] + (sorted_members[-1] + b"3,128,384\n",)
    yield "archive", pack, [(b"\x06", members, None), (b"\x06", sorted_members, order),
                            (b"\x06", updated, None), (b"\x01", updated, None)]

    palette = bytes((x * x + 127) // 255 for x in range(256))
    tiles = (bytes(range(256)) * 4, bytes(reversed(range(256))) * 4)
    revised = (bytes(bytearray(tiles[0])), tiles[1][:-1] + b"\x02")
    yield "pixels", bytes.translate, [(palette, tiles, None), (palette, tiles, None),
                                      (palette, revised, None),
                                      (palette[:-1] + b"\xfa", revised, None)]
    yield "once", pack, [(b"\x06", members[:1], None)]
    yield "append", pack, [(b"\x06", members[:1], None),
                           (b"\x06", (members[0], b"index\n"), None)]
    yield "no-slots", pack, [(b"\x06", members, None), (b"\x06", sorted_members, None)]

    def header(source, width):
        return source[:width[0]]

    yield "headers", header, [(b"\x01", (b"x" * 8191 + bytes([end]),), None)
                              for end in range(3)]


def _charges(stats, mode, previous, version, sources, slots):
    """Bookkeeping outside the method. Byte bounds count one side per comparison."""
    if previous is None:
        return
    stats["versions"] += 1
    if previous[1] is not version and len(previous[1]) == len(version):
        stats["version_bytes"] += len(version)
    old = previous[2]
    if previous[1] != version or old is sources:
        return
    if mode == "index":
        stats["indexed"] += len(old)
        stats["probes"] += len(sources)
        stats["key_bytes"] += sum(map(len, old)) + sum(map(len, sources))
        return
    if mode == "whole" and len(old) != len(sources):
        return
    if slots is not None and len(slots) != len(sources):
        slots = None
    for i, src in enumerate(sources):
        stats["probes"] += 1
        if slots is not None and mode != "whole":
            stats["hints"] += 1
            i = slots[i]
        if 0 <= i < len(old) and mode != "identity" and src is not old[i]:
            if len(src) == len(old[i]):
                stats["key_bytes"] += len(src)
            if mode == "whole" and src != old[i]:
                break


def trial(build, jobs, mode):
    """Collect actual builder work and structural accounting for one strategy."""
    from collections import Counter
    stats = Counter()

    def measured(source, version):
        result = build(source, version)
        stats["calls"] += 1
        stats["in"] += len(source)
        stats["out"] += len(result)
        return result

    previous = None
    history = []
    for version, sources, slots in jobs:
        if mode == "aligned":
            slots = None
        _charges(stats, mode, previous, version, sources, slots)
        if mode == "direct":
            outputs = direct(measured, version, sources)
            stats["refs"] += len(outputs)
        else:
            if mode in ("whole", "index"):
                new = _reference(measured, version, sources, previous, mode)
            else:
                new = prepare(measured, version, sources, previous,
                              slots=slots, compare=mode != "identity")
            outputs = new[3]
            if new is not previous:
                stats["snapshots"] += 1
                stats["refs"] += len(outputs)
            previous = new
            size = len(version) + sum(map(len, sources)) + sum(map(len, outputs))
            stats["held"] = max(stats["held"], size)
        history.append(outputs)  # Only the comparison harness retains old answers.
    return history, stats


def main():
    columns = ("calls", "in", "out", "refs", "snapshots", "versions", "version_bytes",
               "probes", "hints", "key_bytes", "indexed", "held")
    print("case method", *columns)
    for name, build, jobs in examples():
        for mode in ("direct", "whole", "index", "aligned", "carry", "identity"):
            output, stats = trial(build, jobs, mode)
            if mode == "direct":
                expected = output
            if output != expected:
                raise AssertionError((name, mode))
            print(name, mode, *(stats[key] for key in columns))
    print("All complete outputs agree.")


if __name__ == "__main__":
    main()
