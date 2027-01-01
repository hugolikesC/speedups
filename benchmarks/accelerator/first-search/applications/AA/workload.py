"""Daily TSV weather reports from four fictional districts.

A regional desk checks station IDs from both active and offline rosters.
It also looks up exact readings and wind/sky pairs from the reports.
Rounded measurements and shared weather fronts make these filters recur.
"""

from random import Random


_DISTRICTS = ("COVE", "VALE", "MESA", "HILL")
_WINDS = ("NE", "NW", "SE", "SW")
# Sky code, typical rain (mm), humidity (%), temperature offset (C).
_SKIES = (
    ("FAIR", 0, 50, 4),
    ("CLDY", 0, 65, 0),
    ("MIST", 0, 90, -4),
    ("SHWR", 2, 80, -2),
    ("RAIN", 8, 95, -3),
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    rows = (length + 63) // 64
    quota = max(2, (terms + 3) // 4)
    areas = _DISTRICTS[:count]
    live = min(quota, len(areas) * (length // 64))
    idle = min(terms - 2, 2 * quota - live)
    active, offline, groups = [], [], []
    for i, area in enumerate(areas):
        serials = rng.sample(range(1, 1000), rows + idle)
        codes = [f"{area}-{s:03d}" for s in serials]
        active.extend(codes[:length // 64])
        offline.extend(codes[rows:])
        stations = []
        for code in codes[:rows]:
            lat = 4520 + 40 * (i // 2) + rng.randrange(30)
            lon = -12280 + 50 * (i % 2) + rng.randrange(40)
            site = f"{area}\t{code}\t{lat / 100:+06.2f}\t{lon / 100:+07.2f}"
            stations.append((site, rng.randrange(-2, 3)))
        groups.append(stations)

    year, first = rng.randrange(2000, 2026), rng.randrange(12)
    files = []
    for i in range(count):
        season, day = divmod(first + i // len(groups), 62)
        date = f"{year + season}-{7 + day // 31:02d}-{1 + day % 31:02d}"
        front, wind = rng.choice(_SKIES), rng.choice(_WINDS)
        base = rng.randrange(18, 29)
        lines = []
        for site, bias in groups[i % len(groups)]:
            sky, wet, rh, adjust = front if rng.randrange(5) else rng.choice(_SKIES)
            temp = base + bias + adjust + rng.randrange(-4, 5) / 2
            rain = wet * rng.choice((0.5, 1, 1, 2))
            humidity = rh + rng.choice((-5, 0, 0, 5))
            direction = wind if rng.randrange(4) else rng.choice(_WINDS)
            # Each complete station observation occupies 64 ASCII bytes.
            lines.append(
                f"{date}\t{site}\t{temp:+05.1f}\t{rain:05.1f}\t"
                f"{humidity:03d}\t{direction}\t{sky}\n"
            )
        files.append("".join(lines).encode("ascii")[:length])

    roster = rng.sample(active, live) + rng.sample(offline, idle)
    words = [f"\t{code}\t".encode("ascii") for code in roster]
    for _ in range(terms - len(words)):
        sheet = rng.choice(files)
        start = 64 * rng.randrange(length // 64)
        fields = sheet[start:start + 64].split(b"\t")
        col = rng.randrange(5, 9)
        if col == 8:
            words.append(b"\t" + fields[8] + b"\t" + fields[9])
        else:
            words.append(b"\t" + fields[col] + b"\t")
    rng.shuffle(words)
    return tuple(files), tuple(words)
