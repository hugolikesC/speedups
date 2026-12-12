"""Fresh records for three pure conversions. Only the standard library is needed."""

from random import Random
from struct import Struct


def _draws(seed, stream):
    # Private generators make the order of calls to the factories irrelevant.
    draw = Random(f"{stream}/{seed}").random
    return lambda limit: int(draw() * limit)


def _clock(quarter):
    return f"{quarter // 4:02d}:{15 * (quarter % 4):02d}"


def _schedules(seed):
    """Weekly opening hours for branches sharing a small menu of schedules."""
    draw = _draws(seed, "hours")

    def plan():
        return 28 + draw(12), 44 + draw(8), 2 + draw(3), 64 + draw(17), draw(3)

    menus = [plan() for _ in range(12)]
    rows = []
    for _ in range(480):
        start, lunch, gap, end, weekend = plan() if draw(10) == 0 else menus[draw(len(menus))]
        morning = f"{_clock(start)}-{_clock(lunch)}"
        weekday = f"{morning},{_clock(lunch + gap)}-{_clock(end)}"
        days = [weekday] * 5 + [morning] * weekend + ["-"] * (2 - weekend)
        rows.append("|".join(days))
    return rows


def _quarter(text):
    return 4 * int(text[:2]) + int(text[3:]) // 15


def _hours(row):
    """Bit i is set iff quarter-hour i of the Monday-first week is open."""
    mask = 0
    for day, spans in enumerate(row.split("|")):
        if spans == "-":
            continue
        for interval in spans.split(","):
            start, stop = map(_quarter, interval.split("-"))
            mask |= ((1 << (stop - start)) - 1) << (96 * day + start)
    return mask


# Transit days, half-kilo limit, base cents, cents per zone, cents per half kilo.
_RATES = (
    (1, 8, 820, 49, 90), (1, 18, 970, 27, 83),
    (2, 12, 460, 36, 65), (2, 28, 540, 22, 69),
    (3, 24, 350, 31, 60), (3, 36, 410, 18, 55),
)


def _parcels(seed):
    draw = _draws(seed, "parcels")
    orders = []
    for wave in range(12):
        zone = 1 + draw(8)
        box = (15 + draw(21), 10 + draw(15), 5 + draw(10))
        for i in range(48):
            stock = draw(10) < 6
            orders.append({
                "id": f"{wave:02d}-{i:03d}",
                "zone": f"{zone if stock else 1 + draw(8):02d}",
                "days": 1 + draw(3),
                "grams": 150 + draw(2200 if stock else 12500),
                "cm": list(box) if stock else [10 + draw(51), 10 + draw(30), 5 + draw(26)],
            })
    return orders


def _rate_key(order):
    # Round the larger of physical and dimensional weight up to half kilos.
    a, b, c = order["cm"]
    units = (max(5 * order["grams"], a * b * c) + 2499) // 2500
    return order["zone"], order["days"], units


def _quote(order):
    zone, deadline, units = _rate_key(order)
    zone = int(zone)
    return min(((base + zone * surcharge + units * step, i)
                for i, (days, cap, base, surcharge, step) in enumerate(_RATES)
                if days <= deadline and units <= cap), default=None)


_HEADER = Struct(">IhH")


def _packets(seed):
    """A sequence number, centidegrees, battery millivolts and 1,024 samples."""
    first = _draws(seed, "packets")(1 << 32)
    wave = bytes(range(256)) * 5
    rows = []
    for i in range(3072):
        # A retransmission at each positive multiple of 53, with fresh bytes.
        seq = (first + i - i // 53) & 0xffffffff
        header = _HEADER.pack(seq, 2100 + seq % 181, 3300 + seq % 901)
        phase = (seq * 17) % 256
        rows.append(header + wave[phase:phase + 1024])
    return rows


def cases(seed):
    """Yield a name, conversion, fresh list factory and optional reuse key."""
    yield "k-opening-hours", _hours, lambda: _schedules(seed), None
    yield "k-parcel-rates", _quote, lambda: _parcels(seed), _rate_key
    yield "k-packet-index", _HEADER.unpack_from, lambda: _packets(seed), None
