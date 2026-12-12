"""A museum stocktake and gallery label proofs from invented records."""

from collections import namedtuple
from html import escape
from random import Random
from types import MappingProxyType


def _rank(mark):
    """Sort unpadded accession marks by year, acquisition lot and component."""
    if not 8 <= len(mark) <= 10:
        return None
    try:
        year, lot, piece = mark.split(".")
        return (int(year) * 1000 + int(lot)) * 10 + int(piece)
    except ValueError:
        return None


def _drawers(seed):
    rng = Random(seed)
    counts = [rng.randint(12, 15) for _ in range(38)]
    serials = {}
    lots = []
    for _ in range(sum(counts)):
        year = rng.randint(1980, 2009)
        serials[year] = serials.get(year, 0) + 1
        lot = serials[year]
        pieces = rng.randint(1, 3)
        lots.append([f"{year}.{lot}.{part}" for part in range(1, pieces + 1)])

    # Physical storage follows neither acquisition year nor accession number.
    # Parts of a single acquisition stay together in one drawer.
    rng.shuffle(lots)
    drawers = []
    start = 0
    for width in counts:
        drawers.append([key for lot in lots[start:start + width] for key in lot])
        start += width
    return drawers


_Record = namedtuple("_Record", "title medium first last mm approved")


def _installation(seed):
    """Return a read-only catalogue and the placement of objects in six rooms."""
    rng = Random(f"gallery-{seed}")
    materials = [("ink on paper", 2), ("brass & enamel", 3),
                 ("woven linen", 2), ("glazed clay", 3)]
    motifs = ("Reeds & ripples", "Lattice", "Garden forms", "Blue bands",
              "Mountain study", "Light & shadow", "Tide marks", "Crossing lines")
    records = {}
    rooms = []
    for room in range(6):
        displays = []
        rng.shuffle(materials)
        for medium, axes in materials:
            display = []
            series = rng.choice(motifs)
            for number in range(1, rng.randint(7, 12) + 1):
                key = f"MX-{len(records) + 1:04d}"
                first = 1820 + 30 * room + rng.randrange(20)
                last = first + rng.choice((0, 0, 0, 3, 5, 10))
                mm = tuple(rng.randint(35, 890) for _ in range(axes))
                approved = number == 1 or rng.randrange(8) != 0
                records[key] = _Record(f"{series} {number}", medium, first, last, mm, approved)
                display.append(key)
            displays.append(tuple(display))
        rooms.append(tuple(displays))
    return MappingProxyType(records), tuple(rooms)


def _proofs(records, rooms):
    batches = []

    def add(keys):
        # Simulate IDs read afresh for each panel or photograph.
        batches.append([key.encode("ascii").decode("ascii") for key in keys])

    for room in rooms:
        objects = [key for display in room for key in display]
        add(objects)
        for display in room:
            # A three-dimensional object also has a side photograph.
            add(key for key in display
                for _ in range(2 if len(records[key].mm) == 3 else 1))
        guide = [display[0] for display in room]
        mounting_order = sorted(objects, key=lambda key: len(records[key].mm))
        add(guide + mounting_order)
    return batches


def cases(seed):
    """Yield two independent, fully materialized sequences of request lists."""
    yield "c-accession-order", _rank, _drawers(seed)
    records, rooms = _installation(seed)

    def label(key):
        record = records.get(key)
        if record is None or not record.approved:
            return None
        date = str(record.first)
        if record.last != record.first:
            date += f"–{record.last}"
        size = " × ".join(f"{mm // 10}.{mm % 10}" for mm in record.mm)
        return (f'<label id="{key}"><title>{escape(record.title)}</title>'
                f'<date>{date}</date><medium>{escape(record.medium)}</medium>'
                f'<size>{size} cm</size></label>')

    yield "c-gallery-proofs", label, _proofs(records, rooms)
