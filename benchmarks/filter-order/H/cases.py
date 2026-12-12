"""Three generated eligibility batches with no cached decisions."""
from random import Random


# Railway party bookings. One bit per seat, eight four-seat compartments.
def _compartment(r):
    common = (1 << 32) - 1
    for free in r["free"]:
        common &= free
    party = r["adults"] + r["children"]
    while common:
        if (common & 15).bit_count() >= party:
            return True
        common >>= 4
    return False


def _fare(r):
    adult = r["fare_cents"]
    return adult * r["adults"] + ((adult + 1) // 2) * r["children"] <= r["budget_cents"]


def _window(r):
    return r["earliest"] <= r["depart"] and r["arrive"] <= r["latest"]


def _rail(rng):
    rows = []
    for _ in range(9000):
        party = rng.randint(1, 4)
        adults = rng.randint(1, party)
        legs = rng.randint(2, 6)
        earliest = rng.randint(360, 1080)
        depart = earliest + rng.randint(-75, 150)
        # Some bookings span every leg. Other passengers use individual legs.
        available = rng.getrandbits(32) | rng.getrandbits(32)
        free = tuple(available & (rng.getrandbits(32) | rng.getrandbits(32))
                     for _ in range(legs))
        rows.append({
            "adults": adults, "children": party - adults, "free": free,
            "earliest": earliest, "latest": earliest + rng.randint(90, 255),
            "depart": depart, "arrive": depart + legs * 18 + rng.randint(8, 30),
            "fare_cents": 650 + legs * rng.randint(250, 650),
            "budget_cents": party * rng.randint(1000, 3400),
        })
    return rows


# Event room bookings. Guests require seats. Staff count towards occupancy.
def _occupancy(r):
    return r["guests"] + r["staff"] <= r["limit"]


def _seating(r):
    total = 0
    for seats, one_blocked in r["tables"]:
        total += seats - one_blocked
    return total >= r["guests"]


def _slot(r):
    requested = ((1 << r["length"]) - 1) << r["start"]
    return (r["busy"] & requested) == 0


def _rooms(rng):
    rows = []
    for _ in range(8500):
        count = rng.randint(5, 14)
        tables = tuple((rng.randint(7, 8), rng.randrange(4) == 0) for _ in range(count))
        # A 32-slot half-hour calendar includes bookings and overlapping holds.
        busy = 0
        for _ in range(rng.randint(1, 3)):
            span = rng.randint(2, 5)
            busy |= ((1 << span) - 1) << rng.randint(0, 32 - span)
        length = rng.randint(2, 5)
        rows.append({
            "guests": rng.randint(25, 120), "staff": rng.randint(2, 12),
            "limit": 8 * count + rng.randint(0, 9), "tables": tables,
            "busy": busy, "length": length, "start": rng.randint(0, 32 - length),
        })
    return rows


# Electric van dispatch. Local manifests arrive before longer regional ones.
def _payload(r):
    return sum(r["kg"]) <= r["payload_kg"]


def _clearance(r):
    return r["height_cm"] <= r["entrance_cm"]


def _charge(r):
    needed = sum(km * wh_per_km for km, wh_per_km in r["legs"])
    return needed + r["reserve_wh"] <= r["charge_wh"]


def _vans(rng):
    rows = []
    for regional in (False, True):
        for _ in range(4500):
            parcels = rng.randint(4, 10) if regional else rng.randint(12, 22)
            weights = tuple(rng.randint(14, 60) for _ in range(parcels))
            low, high = (22, 65) if regional else (2, 16)
            legs = tuple((rng.randint(low, high), rng.randint(180, 285))
                         for _ in range(rng.randint(3, 7)))
            rows.append({
                "kg": weights, "payload_kg": rng.randint(380, 650), "legs": legs,
                "charge_wh": rng.randint(33000, 55000), "reserve_wh": 5000,
                "height_cm": rng.choice((180, 205, 230, 260)),
                "entrance_cm": rng.choice((215, 225, 240, 260, 310, 370)),
            })
    return rows


def cases(seed):
    """Return three fresh lists of mutable request records in feed order."""
    rng = Random(seed)
    return [
        ("h-rail", (_compartment, _fare, _window), _rail(rng)),
        ("h-rooms", (_occupancy, _seating, _slot), _rooms(rng)),
        ("h-vans", (_payload, _clearance, _charge), _vans(rng)),
    ]
