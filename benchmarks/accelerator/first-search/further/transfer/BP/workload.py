"""Binary stock exports from depots with four storage zones each.

Each 16-byte row holds a zone ID, aisle, quantity, a pack descriptor and
a product tag. The last two fields have type and length in the first byte
and zero padding outside the tag. A catalog check searches for live pack
descriptors and a mix of current and withdrawn product codes. The latter
share the live formats but never enter inventory. Only tag headers use
bytes above 0xBF, so payloads cannot imitate a tag or extend a shorter one.
"""

from random import Random


def generate(seed, count, length, terms):
    rng = Random(seed)
    rows = length // 16
    singles = [bytes((0xD1, kind)) for kind in range(16, 32)]
    packs = [bytes((0xD2, kind, size)) for kind in range(16, 32)
             for size in (6, 12, 24)]
    per_kind = min(16, terms // 16)
    words = rng.sample(singles, per_kind) + rng.sample(packs, per_kind)

    products = []
    for offset in range(7):
        digits = offset + 3
        live = len(range(offset, 4 * rows, 7))
        requested = len(range(offset, terms - 2 * per_kind, 7))
        withdrawn = requested // 2
        numbers = rng.sample(range(10 ** digits), live + withdrawn)
        header = bytes((0xE0 + digits,))
        tags = [header + f"{code:0{digits}d}".encode("ascii") for code in numbers]
        words.extend(tags[:requested])
        products.extend(tags[withdrawn:])

    # A product keeps its pack size even when stored in another zone.
    descriptors = singles + packs
    rng.shuffle(descriptors)
    rng.shuffle(products)
    stock = [descriptors[i % len(descriptors)].ljust(3, b"\0") + tag.ljust(10, b"\0")
             for i, tag in enumerate(products)]
    files = []
    for zone in range(count):
        if zone % 4 == 0:
            rng.shuffle(stock)
        start = (zone % 4) * rows
        files.append(b"".join(
            bytes((zone, rng.randrange(1, 65), rng.randrange(181))) + item
            for item in stock[start:start + rows]
        ))
    rng.shuffle(words)
    return tuple(files), tuple(words)
