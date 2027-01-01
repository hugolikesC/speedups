"""Check column layouts in a toy tile editor's binary map pages.

A migration looks for individual column labels and short runs of adjacent
labels, including their zero delimiters. Current layouts occur in the first
tile of each page. Retired variants share the same column families but use
field numbers that the editor never writes.
"""

from random import Random


def generate(seed, count, length, terms):
    rng = Random(seed)
    # Terrain, color, texture, lighting, motion and collision each have a
    # family byte with the high bit set and a nonzero field number.
    families = []
    for family in range(6):
        numbers = rng.sample(range(1, 128), 64)
        families.append([bytes((128 + family, number)) for number in numbers])

    files = []
    for page in range(count):
        layout = [fields[page % 32] for fields in families]
        data = bytearray()
        for tile in range((length + 31) // 32):
            columns = layout.copy()
            if tile and rng.randrange(4):
                slot = rng.randrange(6)
                columns[slot] = families[slot][rng.randrange(32)]

            # A 32-byte tile has a header, six labels and six values.
            # Header indices and property values use only seven-bit bytes.
            data.extend(b"TL")
            data.extend((page >> 7, page & 127, tile >> 14,
                         (tile >> 7) & 127, tile & 127, 0))
            data.extend(b"\0".join(columns))
            data.append(0)
            data.extend(rng.randrange(128) for _ in columns)
        files.append(bytes(data[:length]))

    current = []
    retired = []
    for version in range(min(count, 32)):
        layout = [fields[version] for fields in families]
        for end, fields in enumerate(families):
            # A retired run differs in just the last column label.
            for start in range(max(0, end - 2), end + 1):
                prefix = b"\0" + b"".join(tag + b"\0" for tag in layout[start:end])
                if 11 + 3 * end <= length:
                    current.append(prefix + layout[end] + b"\0")
                retired.append(prefix + fields[version + 32] + b"\0")

    live = min(len(current), 2 * terms // 3)
    if terms - live > len(retired):
        # A larger audit also checks mixed versions in neighboring columns.
        for left, right in zip(families, families[1:]):
            for i, head in enumerate(left[:32]):
                for j, tail in enumerate(right[32:]):
                    if i != j:
                        retired.append(b"\0" + head + b"\0" + tail + b"\0")
    words = rng.sample(current, live) + rng.sample(retired, terms - live)
    rng.shuffle(words)
    return tuple(files), tuple(words)
