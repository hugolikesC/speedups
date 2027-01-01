"""Plan storage for a sequence of full, uncompressed snapshots.

Every fifth sample triggers a copy of all samples collected so far,
plus one header. The stop count is exclusive. The same long run can
be specified by a literal, a default argument or an explicit bound.
Only the byte counts are calculated.
"""


def fixed_archive(record_bytes=24, header_bytes=64):
    return sum(
        count * record_bytes + header_bytes
        for count in range(5, 1_000_000_000_001, 5)
    )


def archive(stop=1_000_000_000_001, record_bytes=24):
    total = 0
    for count in range(5, stop, 5):
        total += count * record_bytes + 64
    return total


def _bytes(stop, width, header):
    # With k snapshots, record counts are 5, 10, ..., 5*k.
    # Pairing the ends gives an average of 5*(k+1)/2 per snapshot.
    k = max(0, (stop - 1) // 5)
    return k * header + 5 * width * k * (k + 1) // 2


def witnesses():
    limit = 1_000_000_000_001
    return [
        (fixed_archive, (), {}, _bytes(limit, 24, 64)),
        (fixed_archive, (8,), {}, _bytes(limit, 8, 64)),
        (fixed_archive, (), {"header_bytes": 16}, _bytes(limit, 24, 16)),
        (archive, (), {}, _bytes(limit, 24, 64)),
        (archive, (), {"record_bytes": 8}, _bytes(limit, 8, 64)),
        (archive, (limit - 1,), {}, _bytes(limit - 1, 24, 64)),
        (archive, (5_000_001, 12), {}, _bytes(5_000_001, 12, 64)),
        (archive, (), {"stop": 10**15}, _bytes(10**15, 24, 64)),
    ]
