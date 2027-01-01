"""Check rainfall codes from a draft almanac against quarterly rows in print.

Each gauge reports wet days and total rainfall in tenths of a millimetre.
Some draft entries list only a gauge and month. Others retain the printed
reading or differ by a small correction to the monthly total. Each gauge
and month occurs once, so a corrected code cannot match another reading.
"""

from random import Random


def generate(seed, count, length, terms):
    rng = Random(seed)
    first_year = rng.randint(1920, 1950)
    gauges = rng.sample(range(100, 1000), count)
    files = []
    records = []
    for gauge in gauges:
        page = bytearray(f"Rainfall almanac  |  Gauge {gauge}\n", "ascii")
        page.extend(b"Gauge / Year-Month / Wet days / Rain (0.1 mm)\n")
        wet_season = rng.randrange(12)
        average = rng.randint(15, 70)
        for index in range(length // 19 + 1):
            years, month = divmod(index, 12)
            days = rng.randint(1, 9)
            if (month - wet_season) % 12 < 4:
                days += rng.randint(5, 12)
            rain = rng.randint(days * (average - 9), days * (average + 18))
            label = f"{gauge}/{first_year + years}-{month + 1:02d}"
            code = f"{label}/{days:02d}/{rain:04d}"
            page.extend(code.encode("ascii"))
            if len(page) <= length:
                records.append((label, days, rain))
            page.extend(b"\n" if month % 3 == 2 else b" | ")
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))

    # Sample only complete entries, since the excerpt may end mid-row.
    words = []
    for i, (label, days, rain) in enumerate(rng.sample(records, terms)):
        if i % 5 == 0:
            text = label
        else:
            if i % 5 in (1, 2):
                rain += rng.randint(1, 9)
            text = f"{label}/{days:02d}/{rain:04d}"
        words.append(text.encode("ascii"))
    rng.shuffle(words)
    return tuple(files), tuple(words)
