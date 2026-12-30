"""Independent synthetic two-key applications for in-memory ranking.

Each group of eight shares a primary type. Two applications read two fields,
three compute the primary and three compute the secondary. Arrival order
ranges from consecutive records through batches to shuffled observations.
The last field is an opaque receipt. It never breaks a tie. The caller sets
the request length independently of record generation.
"""

from random import Random


CASES = (
    "lifts", "tides", "bowling", "cells", "optics", "roasting", "silos", "bottling",
    "billboards", "alloys", "auctions", "rooms", "issues", "water", "solar", "cache",
    "wafers", "rail", "bridge", "barcodes", "fibre", "seismic", "swimming", "cad",
)


def _first(row):
    return row[0]


def _second(row):
    return row[1]


def _pins(row):
    return -sum(row[0])


def _shortfall(row):
    # Twelve equal five-minute intervals. Keep the common factor of twelve.
    return 12 * row[2] - sum(row[0])


def _spread(row):
    return max(row[0]) - min(row[0])


def _cup_score(row):
    scores = row[1]
    return -(sum(scores) - min(scores) - max(scores))


def _moisture(row):
    wet, dry = row[1], row[2]
    return (wet - dry) * 10000 // wet


def _fill_error(row):
    return abs(row[1] - row[2])


def _lot(row):
    return f"{row[0]}-{row[2]:05d}"


def _room(row):
    return f"{row[0].strip().upper()} {row[2]:03d}"


def _component(row):
    return "/".join(part.strip().casefold() for part in row[0].split("."))


def _supply(row):
    return row[1] // row[2]


def _output(row):
    return sum(row[1])


def _savings(row):
    return -(row[1] - row[2]) * row[3]


def _shape(row):
    return bytes(row[0].count(suit) for suit in range(4))


def _packed_digits(row):
    # The scanners store two decimal digits per byte.
    return bytes.fromhex(row[0])


def _tray(row):
    return bytes((row[0], row[2], row[3]))


def _gaps(row):
    return 64 - row[1].bit_count()


def _elapsed(row):
    return sum(row[1])


def _footprint(row):
    x0, y0, x1, y1 = row[1]
    return (x1 - x0) * (y1 - y0)


def make(code, n, seed):
    """Return a title, tuple of records, two pure key functions and field indices."""
    rng = Random(seed)
    draw, pick = rng.randrange, rng.choice
    indices = range(n)
    left, right = _first, _second

    if code == "lifts":
        title = "Lift diagnostics by controller cycle and event code"
        origin = draw(100000, 900000)
        data = ((origin + i // 3, draw(8).to_bytes(2, "big")) for i in indices)
    elif code == "tides":
        title = "Harbour tide residuals by signed millimetres and gauge code"
        left, right = _second, _first
        data = ((f"G{draw(20):02d}", draw(-360, 361)) for _ in indices)
    elif code == "bowling":
        title = "Tenpin standings by descending three-game total and team number"
        left = _pins
        data = ((tuple(draw(70, 261) for _ in range(3)), draw(1, 49)) for _ in indices)
    elif code == "cells":
        title = "Battery cell tests by capacity shortfall and production batch"
        left = _shortfall
        data = ((tuple(draw(1800, 2601) for _ in range(12)), i // 40, 2200) for i in indices)
    elif code == "optics":
        title = "Lens bench results by focus spread and coating"
        left = _spread
        data = ((tuple(draw(-60, 61) for _ in range(5)), pick(("AR", "UV", "IR")))
                for _ in indices)
    elif code == "roasting":
        title = "Coffee roasting trials by lot and highest trimmed panel score"
        right = _cup_score
        data = ((i // 24, tuple(draw(65, 96) for _ in range(5))) for i in indices)
    elif code == "silos":
        title = "Grain samples by silo number and moisture in basis points"
        right = _moisture
        data = ((draw(16), draw(960, 1041), draw(810, 941)) for _ in indices)
    elif code == "bottling":
        title = "Bottling checks by filling head and deviation from target volume"
        right = _fill_error
        data = ((i % 6, draw(485, 516), 500) for i in indices)

    elif code == "billboards":
        title = "Digital billboard schedule by quarter-hour slot and screen address"
        start = draw(1000, 5000)
        data = ((f"Day {start + i // 96} {i // 4 % 24:02d}:{15 * (i % 4):02d}",
                 draw(256).to_bytes(2, "big")) for i in indices)
    elif code == "alloys":
        title = "Steel coils by alloy designation and strip thickness"
        grades = ("A36", "S235", "S355", "304", "316", "430")
        data = ((pick(grades), draw(4, 41)) for _ in indices)
    elif code == "auctions":
        title = "Auction photographs by catalogue lot and image number"
        left = _lot
        # Each consignment arrives with its most recent lot first.
        data = ((f"Sale{i // 128:03d}", draw(1, 7), 32 - (i % 128) // 4) for i in indices)
    elif code == "rooms":
        title = "Hotel room inspections by normalized wing and room then week"
        left = _room
        wings = (" East", "EAST", "west ", "West", "annex", "ANNEX ")
        data = ((pick(wings), draw(1, 53), draw(101, 481)) for _ in indices)
    elif code == "issues":
        title = "Software issue backlog by normalized component path and priority"
        left = _component
        areas = ("Editor", " export ", "Print", "EDITOR ", "Layout")
        panels = ("Preview", " Styles", "History", "Tools", "Canvas", "Tabs")
        data = ((f"App.{pick(areas)}.{pick(panels)}", draw(1, 5)) for _ in indices)
    elif code == "water":
        title = "Reservoir inventory by district and whole days of supply"
        right = _supply
        data = ((f"D{draw(60):02d}", draw(10000, 90000), draw(250, 851)) for _ in indices)
    elif code == "solar":
        title = "Solar array checks by combiner and total recorded output"
        right = _output
        data = ((f"Box-{i // 32 % 12:02d}", tuple(draw(800) for _ in range(10)))
                for i in indices)
    elif code == "cache":
        title = "Content cache report by region and most transfer bytes saved"
        right = _savings
        zones = ("north", "east", "south", "west")
        data = ((pick(zones), draw(10000, 50001), draw(500, 9000), draw(1, 500))
                for _ in indices)

    elif code == "wafers":
        title = "Wafer probe results by fabrication lot and die position"
        base = draw(1000000)
        data = (((base + i // 192).to_bytes(6, "big"), draw(192)) for i in indices)
    elif code == "rail":
        title = "Rail station departure archive by packed minute and platform"
        start = draw(1000000, 2000000)
        data = (((start - i).to_bytes(4, "big"), draw(1, 17)) for i in indices)
    elif code == "bridge":
        title = "Bridge deal index by four suit lengths and board number"
        left = _shape
        data = ((tuple(c // 13 for c in rng.sample(range(52), 13)), 1 + i // 4) for i in indices)
    elif code == "barcodes":
        title = "Retail scanner catalogue by packed decimal item code and pack size"
        left = _packed_digits
        data = ((f"6201{draw(2300):08d}", pick((1, 2, 6, 12, 24))) for _ in indices)
    elif code == "fibre":
        title = "Fibre splices by exchange, cabinet and tray, then strand"
        left = _tray
        data = ((draw(64), draw(1, 25), draw(16), draw(8)) for _ in indices)
    elif code == "seismic":
        title = "Seismic archive by channel and number of missing sample windows"
        right = _gaps
        channels = (b"HHZ", b"HHN", b"HHE")
        data = ((pick(channels), rng.getrandbits(64) | rng.getrandbits(64)) for _ in indices)
    elif code == "swimming":
        title = "Swimming heats by event code and total split time"
        right = _elapsed
        events = (b"200FR", b"200BK", b"200IM", b"200BR", b"200FL")
        data = ((events[i // 8 % len(events)], tuple(draw(2400, 5100) for _ in range(4)))
                for i in indices)
    elif code == "cad":
        title = "CAD drawing inventory by binary layer ID and bounding box area"
        right = _footprint
        boxes = ((draw(100), draw(100), draw(101, 501), draw(101, 501)) for _ in indices)
        data = ((draw(128).to_bytes(2, "big"), box) for box in boxes)
    else:
        raise ValueError(code)

    direct = {_first: 0, _second: 1}
    fields = [direct.get(left), direct.get(right)]
    rows = tuple((*values, rng.getrandbits(96).to_bytes(12, "big")) for values in data)
    return title, rows, left, right, fields
