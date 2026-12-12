"""Synthetic home electricity reports and a water meter display."""
from random import Random


def meter_year(seed):
    """Freeze 52 weeks of half-hour consumption in whole watt-hours."""
    rng = Random(f"electricity/{seed}")
    days = []
    for day in range(52 * 7):
        base = rng.randrange(35, 91)
        row = [base + rng.randrange(35) for _ in range(48)]
        morning = rng.randrange(12, 15) + (3 if day % 7 >= 5 else 0)
        evening = rng.randrange(34, 39)
        for slot in range(morning, morning + 3):
            row[slot] += rng.randrange(90, 380)
        for slot in range(evening, evening + 5):
            row[slot] += rng.randrange(110, 460)
        if rng.randrange(3) == 0:
            start = rng.randrange(16, 43)
            row[start] += rng.randrange(350, 850)
            row[start + 1] += rng.randrange(100, 300)
        days.append(tuple(row))
    return tuple(days)


def reporter(days):
    """Bind an immutable series to one reporting year."""
    def report(key):
        if (len(key) != 5 or key[0] != "W" or key[3] != "-" or
                not key.isascii() or not key[1:3].isdigit() or key[4] not in "1234567"):
            return None
        week = int(key[1:3])
        if not 1 <= week <= 52:
            return None
        row = days[7 * (week - 1) + int(key[4]) - 1]
        peak = start = 0
        for slot in range(47):
            energy = row[slot] + row[slot + 1]
            if energy > peak:
                peak = energy
                start = slot
        time = f"{start // 2:02d}:{30 * (start % 2):02d}"
        return f"{key},{sum(row)},{sum(row[32:42])},{peak},{time}"

    return report


def _reports():
    return [[f"W{week:02d}-{day}" for week in range(end - 3, end + 1)
             for day in range(1, 8)] for end in range(4, 53)]


# Segment bits run clockwise from the top, with the middle bar in bit 6.
_DIGITS = bytes.maketrans(b"0123456789", bytes((
    0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F,
)))


def display(key):
    """Encode an eight-digit decilitre register as cubic metres on a panel."""
    if len(key) != 8 or not key.isascii() or not key.isdigit():
        return None
    frame = bytearray(key, "ascii").translate(_DIGITS)
    frame[3] |= 0x80
    return bytes(frame)


def _water_readings(seed):
    rng = Random(f"water/{seed}")
    millilitres = rng.randrange(50_000_000, 600_000_000)
    packets = []
    for _ in range(4):
        pause = rng.randrange(7, 21)
        flow = rng.randrange(90, 190)
        for minute in range(5):
            packet = []
            for second in range(60):
                if minute > 0 or second >= pause:
                    millilitres += flow + rng.randrange(-8, 9)
                packet.append(f"{millilitres // 100:08d}")
            packets.append(packet)
    return packets


def cases(seed):
    yield "l-electricity-reports", reporter(meter_year(seed)), _reports()
    yield "l-water-display", display, _water_readings(seed)
