"""Fixed-size excerpts from synthetic lamp photometry logs.

Each TSV file follows a detector along one vertical plane in half-degree
steps. Each lamp has twelve planes spaced 30 degrees apart. Searches ask
for named measurements across lamps, sometimes at a specific direction.
The requested directions include intermediate planes a finer scan would
have measured. Those queries miss even when the measurement name occurs.
"""

from random import Random


_HEADER = b"lamp\tplane\tangle_deg\tmeasurement\tvalue\n"
_NAMES = ("illuminance_lx", "luminous_intensity_cd", "color_temperature_K",
          "ambient_light_lx")


def generate(seed, count, length, terms):
    rng = Random(seed)
    files = []
    directions = []
    for index in range(count):
        lamp, plane_index = divmod(index, 12)
        if plane_index == 0:
            peak = rng.randint(8000, 23000)  # centilux at five metres
            temperature = rng.choice((2700, 3000, 4000, 5000))
        plane = plane_index * 30
        log = bytearray(_HEADER)
        for step in range(181):
            angle = f"{step / 2:.1f}"
            # A smooth beam with half the peak illuminance at 20 degrees.
            centilux = peak * 1600 // (1600 + step * step) + rng.randint(-3, 3)
            readings = (
                f"{centilux / 100:.2f}",
                f"{centilux / 4:.2f}",  # lux times distance squared
                str(temperature + rng.randint(-30, 30)),
                f"{rng.randint(5, 30) / 1000:.3f}",
            )
            for name, value in zip(_NAMES, readings):
                row = f"L{lamp:04d}\tC{plane:03d}\t{angle}\t{name}\t{value}\n"
                log.extend(row.encode("ascii"))
                if lamp == 0 and len(log) <= length:
                    directions.append((plane, angle, name))
            if len(log) >= length:
                break
        files.append(bytes(log[:length]))

    words = [f"\t{name}\t".encode("ascii") for name in _NAMES]
    sample = rng.sample(directions, terms - len(words))
    for i, (plane, angle, name) in enumerate(sample):
        if i % 3 == 0:
            plane += 15
        words.append(f"C{plane:03d}\t{angle}\t{name}\t".encode("ascii"))
    rng.shuffle(words)
    return tuple(files), tuple(words)
