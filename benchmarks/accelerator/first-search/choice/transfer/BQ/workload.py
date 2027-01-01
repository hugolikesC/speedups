"""Find damaged passages in transcriptions of archived shipping manifests.

Each unreadable word gets a placeholder describing the damage. A tear or
a stain often covers several words in a row. Restorers search for a change
in damage type, sometimes at the start of a particular field. Their full
list of labels includes two kinds of damage absent from this collection.
"""

from random import Random


LABELS = ("[torn]", "[faded]", "[stain]", "[fold]", "[hole]", "[blur]",
          "[glare]", "[mould]")
FIELDS = ("Origin", "Destination", "Cargo", "Packing", "Crate marks",
          "Dimensions", "Condition", "Notes")


def generate(seed, count, length, terms):
    rng = Random(seed)
    labels = rng.sample(LABELS, len(LABELS))
    active = labels[:-2]
    volume = rng.randint(100, 999)
    files = []
    for page in range(count):
        text = bytearray(f"Manifest volume {volume}  leaf {page + 1}\n", "ascii")
        # Consecutive fields on the same page often share the same damage.
        first = page % len(active)
        for line in range(length // 20 + 1):
            field = FIELDS[line % len(FIELDS)]
            if field == FIELDS[0]:
                text.extend(f"\nLot {line // len(FIELDS) + 1}\n".encode("ascii"))
            if line and rng.randrange(3) == 0:
                first = rng.randrange(len(active))
            second = (first + rng.randrange(1, len(active))) % len(active)
            left = [active[first]] * rng.randint(1, 5)
            right = [active[second]] * rng.randint(2, 7)
            entry = field + " | " + " ".join(left + right) + "\n"
            text.extend(entry.encode("ascii"))
            if len(text) >= length:
                break
        files.append(bytes(text[:length]))

    # Look up individual labels and sequences of one to four identical
    # placeholders followed by a different label. A blank prefix permits
    # a sequence anywhere within the field.
    queries = labels[:2] + labels[-2:]
    prefixes = ("",) + tuple(field + " | " for field in FIELDS)
    changes = [(a, b) for a in LABELS for b in LABELS if a != b]
    slots = len(prefixes) * len(changes) * 4
    for index in rng.sample(range(slots), terms - len(queries)):
        pattern, extra = divmod(index, 4)
        field, pair = divmod(pattern, len(changes))
        before, after = changes[pair]
        queries.append(prefixes[field] + (before + " ") * (extra + 1) + after)
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
