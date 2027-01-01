"""A positional-only stop can hide a long sum even when callers supply
only a small starting index or a small keyword argument. Other calls
override the same stop by position.
"""


def added_pairs(first=0, stop=1_000_000_000_003, /):
    """Count new pairs when a catalogue grows from first to stop entries."""
    return sum(i for i in range(first, stop))


def snapshot_bytes(stop=8_000_001, /, *, record_size=24, header=64):
    """Count bytes in full snapshots taken just before each record is added."""
    return sum(header + i * record_size for i in range(stop))


def witnesses():
    rows = []
    for args in ((), (37,), (19, 1_000_019), (8, 1_000_000_000_000_000)):
        first = args[0] if args else 0
        stop = args[1] if len(args) == 2 else 1_000_000_000_003
        # Subtract the pairs that already existed from all unordered pairs.
        pairs = stop * (stop - 1) // 2 - first * (first - 1) // 2
        rows.append((added_pairs, args, {}, pairs))

    for args, options in (
        ((), {"record_size": 12}),
        ((), {"header": 128}),
        ((1_000_000,), {}),
        ((300_000_000_007,), {"record_size": 7, "header": 31}),
    ):
        stop = args[0] if args else 8_000_001
        header = options.get("header", 64)
        width = options.get("record_size", 24)
        # Pair snapshots in forward and reverse order. Each pair contains
        # two headers and exactly stop - 1 records, counting every file twice.
        size = stop * (2 * header + (stop - 1) * width) // 2
        rows.append((snapshot_bytes, args, options, size))
    return rows
