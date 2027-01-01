"""Search fixed-size pages from a vibration test stand for exact readings.

A shaker sweeps upward in 0.2 Hz steps. Each line records its drive frequency,
peak displacement, peak acceleration and housing temperature. A review list
mixes logged readings with frequencies from a finer 0.1 Hz test plan that
fall halfway between the stand's steps. Unit symbols are encoded in UTF-8.
"""

from random import Random


def _frequency(tenths):
    return f"drive={tenths // 10}.{tenths % 10} Hz"


def generate(seed, count, length, terms):
    rng = Random(seed)
    files = []
    readings = {}
    for run in range(count):
        start = 2 * rng.randint(100, 500)
        target = rng.randint(8, 60)
        ambient = rng.randint(187, 263)
        page = bytearray(f"Shaker run {run + 1:04d} | vertical sweep\n", "ascii")
        for sample in range(length // 40 + 1):
            freq = start + 2 * sample
            peak = target + rng.randint(-2, 2)
            temp = ambient + sample // 24
            # Peak acceleration is (2 pi f)^2 times displacement. Use 39.48
            # for 4 pi squared and round to hundredths of a metre per second squared.
            accel = (3948 * freq * freq * peak + 50_000_000) // 100_000_000
            fields = (
                _frequency(freq),
                f"peak={peak} µm",
                f"accel={accel // 100}.{accel % 100:02d} m/s²",
                f"case={temp // 10}.{temp % 10} °C",
            )
            line = (f"{250 * sample:06d} ms  " + "  ".join(fields) + "\n").encode()
            if len(page) + len(line) > length:
                break
            page.extend(line)
            for field in fields:
                readings[field] = None
        # Pad the page after its last complete line to keep UTF-8 units intact.
        files.append(bytes(page).ljust(length))

    chosen = rng.sample(tuple(readings), min(len(readings), terms * 2 // 3))
    extra = rng.sample(range(100, 1500), terms - len(chosen))
    chosen.extend(_frequency(2 * step + 1) for step in extra)
    rng.shuffle(chosen)
    return tuple(files), tuple(query.encode() for query in chosen)
