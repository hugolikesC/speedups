"""Audit corrections in the stock journal of a hardware shop.

Each numbered slip records a recount on two lines. Searches mix complete
corrections, single-line references and recurring count changes. Some use an
alternative item or revised count for the same unique slip, forcing a miss.
Without the slip number a proposed change might turn up in another bin.
"""

from random import Random


ITEMS = (
    "brass hinge", "strap hinge", "gate latch", "hook bolt", "shelf bracket",
    "door stop", "drawer pull", "dowel pin", "coach screw", "wing nut",
    "spring washer", "flat washer", "corner brace", "cup hook", "wall plug",
    "panel pin", "split pin", "bolt cap", "cabinet catch", "picture hook",
)
CHANGES = (-6, -3, -2, -1, 1, 2, 3, 6)


def generate(seed, count, length, terms):
    rng = Random(seed)
    serial = rng.randrange(100000, 800000)
    pages = []
    entries = []
    for page in range(1, count + 1):
        data = bytearray(f"Stock journal / recounts / sheet {page:03d}\n\n", "ascii")
        for _ in range(length // 32 + 1):  # Each slip occupies at least 32 bytes.
            shelf = f"Bin {rng.choice('ABCDEFGH')}{rng.randint(1, 24):02d}"
            item = rng.randrange(len(ITEMS))
            old = rng.randint(10, 96)
            new = old + rng.choice(CHANGES)
            slip = f"slip {serial:06d}"
            header = f"{shelf} | {ITEMS[item]} | {slip}"
            change = f"- {old} pcs\n+ {new} pcs"
            data.extend(f"{header}\n{change}\n\n".encode("ascii"))
            serial += 1
            if len(data) <= length:
                entries.append((shelf, item, slip, change, old, new))
            if len(data) >= length:
                break
        pages.append(bytes(data[:length]))

    # Only complete entries are sampled. Half the queries include a unique ID.
    words = []
    for i, entry in enumerate(rng.sample(entries, terms)):
        shelf, item, slip, change, old, new = entry
        name = ITEMS[item]
        other = ITEMS[(item + rng.randrange(1, len(ITEMS))) % len(ITEMS)]
        alternative = f"- {old} pcs\n+ {2 * old - new} pcs"
        word = (
            f"{shelf} | {name} | {slip}\n{change}",
            f"{slip}\n{alternative}",
            f"{name} | {slip}",
            f"| {other} | {slip}",
            change,
            f"{shelf} | {name}",
            alternative,
            name,
        )[i % 8]
        words.append(word.encode("ascii"))
    rng.shuffle(words)
    return tuple(pages), tuple(words)
