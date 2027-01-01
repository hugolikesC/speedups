"""Synthetic calibration sheets from a lab with 16-channel readouts.

Each table compares readings before and after adjustment against a reference.
Searches use single column headings and adjacent pairs to locate channels,
units and column layouts. Two instrument types are absent from this batch.
"""

from random import Random


# Instrument, engineering unit and full-scale reference value.
_RANGES = (
    ("DC voltage logger", "mV", 500),
    ("AC voltmeter", "V", 120),
    ("Current monitor", "mA", 20),
    ("Thermocouple logger", "°C", 200),
    ("Pressure scanner", "kPa", 100),
    ("Load cell reader", "N", 400),
    ("Displacement gauge", "mm", 24),
    ("Optical power meter", "mW", 80),
    ("Frequency counter", "Hz", 1000),
    ("Resistance bridge", "Ω", 200),
    ("Speed monitor", "rpm", 3600),
    ("Torque indicator", "N·m", 40),
)


def _columns(unit, channel):
    tag = f"CH{channel:02d}"
    return (f"Reference [{unit}]", f"{tag} before [{unit}]",
            f"{tag} after [{unit}]", f"{tag} final error [{unit}]")


def generate(seed, count, length, terms):
    rng = Random(seed)
    instruments = rng.sample(_RANGES, len(_RANGES))
    active = instruments[:-2]
    queries = []
    headers = {}
    for _, unit, _ in instruments:
        queries.append(f"Reference [{unit}]")
        for channel in range(1, 17):
            cols = _columns(unit, channel)
            headers[unit, channel] = (",".join(cols) + "\n").encode()
            queries.extend(cols[1:])
            queries.extend(a + "," + b for a, b in zip(cols, cols[1:]))

    chosen = [f"Reference [{unit}]" for _, unit, _ in instruments[-2:]]
    files = []
    for run in range(count):
        name, unit, scale = active[run % len(active)]
        channels = rng.sample(range(1, 17), 16)
        biases = [rng.randint(-15, 15) for _ in channels]
        if run == 0:
            chosen.extend(_columns(unit, channels[0])[1:3])
        sheet = bytearray(f"Calibration run {run + 1:04d} - {name}\n".encode())
        # Repeat sweeps through the channels, alternating direction.
        for table in range(length // 100 + 1):
            sweep, slot = divmod(table, 16)
            sheet.extend(headers[unit, channels[slot]])
            bias = biases[slot]
            for point in range(5):
                ref = scale * (4 - point if sweep % 2 else point) / 4
                before = ref + (bias + rng.randint(-2, 2)) / 100
                error = rng.randint(-2, 2) / 100
                row = f"{ref:.2f},{before:.2f},{ref + error:.2f},{error:.2f}\n"
                sheet.extend(row.encode())
            if len(sheet) >= length:
                break
        # Keep the final complete CSV row and pad the fixed-size export.
        end = sheet.rfind(b"\n", 0, length) + 1
        files.append(bytes(sheet[:end]).ljust(length))

    remaining = [q for q in queries if q not in chosen]
    chosen.extend(rng.sample(remaining, terms - len(chosen)))
    rng.shuffle(chosen)
    return tuple(files), tuple(term.encode() for term in chosen)
