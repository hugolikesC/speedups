"""Find machine spares across pages of a press shop's stock register.

Parts share a press model and one of four assembly prefixes. A five-digit
drawing number and a revision letter identify the exact part. The search
list mixes stocked revisions with superseded ones that differ only in the
last letter. Each stock count records the current parts in a fresh order.
"""

from random import Random


ASSEMBLIES = (
    ("DRV", ("drive shaft", "idler gear", "belt pulley", "bearing cover")),
    ("FED", ("guide roller", "feed wheel", "stop pin", "strip guide")),
    ("RAM", ("slide plate", "return spring", "piston ring", "wear pad")),
    ("TBL", ("clamp block", "locating pin", "rail spacer", "table insert")),
)
LINE = b"%-20s  %-16s  %5d\n"


def generate(seed, count, length, terms):
    rng = Random(seed)
    # Size the inventory for several rounds of counts across the folder.
    inventory = []
    for drawing in rng.sample(range(100000), count * length // 384):
        assembly, parts = rng.choice(ASSEMBLIES)
        revision = rng.choice("BCDEFGH")
        code = f"PX-8200-{assembly}-{drawing:05d}{revision}".encode("ascii")
        inventory.append((code, rng.choice(parts).encode("ascii")))

    row_size = len(LINE % (b"", b"", 0))
    files = []
    index = 0
    for page in range(1, count + 1):
        data = bytearray(f"Stock register   Page {page}\n", "ascii")
        data.extend(b"Part number           Description       Units\n")
        while len(data) + row_size <= length:
            if index == len(inventory):
                rng.shuffle(inventory)
                index = 0
            code, part = inventory[index]
            data.extend(LINE % (code, part, rng.randrange(121)))
            index += 1
        files.append(bytes(data).ljust(length, b" "))

    current = [code for code, part in inventory]
    words = rng.sample(current, 2 * terms // 3)
    for code in rng.sample(current, terms - len(words)):
        words.append(code[:-1] + bytes([code[-1] - 1]))
    rng.shuffle(words)
    return tuple(files), tuple(words)
