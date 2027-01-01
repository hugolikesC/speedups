"""Locate museum objects by accession number on storage box labels.

Each label lists trays of coins, tokens and medals. A tray holds part
of one acquisition. A stock check asks for individual objects from those
acquisitions, including some held outside the boxes being checked.
"""

from random import Random


OBJECTS = (
    ("coin", "silver"), ("coin", "copper"), ("coin", "bronze"),
    ("trade token", "brass"), ("tram token", "aluminium"),
    ("medal", "bronze"), ("jeton", "pewter"),
)


def _line(text):
    return text.encode("ascii").ljust(63) + b"\n"


def generate(seed, count, length, terms):
    rng = Random(seed)
    first_box = rng.randint(1000, 8000)
    first_year = rng.randint(1960, 1990)
    acquisition = rng.randrange(400)
    stored = []
    elsewhere = []
    files = []

    for box in range(first_box, first_box + count):
        label = bytearray(_line(f"Numismatic collection   Box {box:04d}   Contents"))
        label.extend(_line("Tray  Slot  Accession       Object        Material    Mass (mg)"))
        slots = (length - len(label)) // 64
        for tray in range(1, (slots + 11) // 12 + 1):
            years, lot = divmod(acquisition, 400)
            acquisition += 1
            prefix = f"NM.{first_year + years}.{lot + 1:03d}."
            kind, material = rng.choice(OBJECTS)

            # Randomly partition the object numbers within this lot.
            numbers = rng.sample(range(1, 21), 20)
            used = min(12, slots)
            for slot, number in enumerate(numbers[:used], 1):
                code = f"{prefix}{number:02d}"
                stored.append(code)
                mass = rng.randint(500, 36000)
                label.extend(_line(
                    f"{tray:02d}    {slot:02d}    {code}  {kind:<13} {material:<10} {mass:7d}"
                ))
            elsewhere.extend(f"{prefix}{number:02d}" for number in numbers[used:])
            slots -= used
        files.append(bytes(label).ljust(length))

    present = min(len(stored), 3 * terms // 4)
    requests = rng.sample(stored, present)
    requests.extend(rng.sample(elsewhere, terms - present))
    rng.shuffle(requests)
    return tuple(files), tuple(code.encode("ascii") for code in requests)
