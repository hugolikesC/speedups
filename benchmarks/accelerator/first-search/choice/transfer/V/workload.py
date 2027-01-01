"""Search text exports from vibration test stands for instrument channels.

Each stand has eight wired mounts and four spare positions. An export
logs three selected mounts along three axes. Search lists mix active
channel names, suffixes shared across stands and unwired channel names
from the same equipment inventory.
"""

from random import Random


MOUNTS = (
    "motor_in", "motor_out", "gear_in", "gear_out", "shaft_left", "shaft_right",
    "fan_hub", "fan_rim", "frame_top", "frame_base", "pump_in", "pump_out",
)
SIGNALS = (("accel", "mg", 240), ("velocity", "um/s", 4000), ("travel", "um", 80))
AXES = ("X", "Y", "Z")


def generate(seed, count, length, terms):
    rng = Random(seed)
    stands = [(f"S{i:02d}", rng.sample(MOUNTS, len(MOUNTS))) for i in range(1, 33)]
    files = []
    channels = {}
    for run in range(1, count + 1):
        stand, mounts = rng.choice(stands)
        inputs = []
        for mount in rng.sample(mounts[:8], 3):
            signal, unit, limit = rng.choice(SIGNALS)
            for axis in AXES:
                name = f"{stand}.{mount}.{signal}.{axis}"
                channels[name] = None
                inputs.append((name, unit, limit))

        period = rng.choice((2, 5, 10, 20))
        data = bytearray(f"# Run {run}\ntime_ms,channel,unit,value\n", "ascii")
        tick = 0
        while len(data) < length:
            for name, unit, limit in inputs:
                value = rng.randint(-limit, limit)
                data.extend(f"{tick},{name},{unit},{value}\n".encode("ascii"))
            tick += period
        files.append(bytes(data[:length]))

    # Sample in insertion order so the query list is reproducible.
    names = rng.sample(list(channels), min(terms // 2, len(channels)))
    suffixes = [f"{mount}.{signal}.{axis}" for mount in MOUNTS
                for signal, _, _ in SIGNALS for axis in AXES]
    names.extend(rng.sample(suffixes, min(len(suffixes), terms // 8)))
    spares = [f"{stand}.{mount}.{signal}.{axis}" for stand, mounts in stands
              for mount in mounts[8:] for signal, _, _ in SIGNALS for axis in AXES]
    names.extend(rng.sample(spares, terms - len(names)))
    rng.shuffle(names)
    return tuple(files), tuple(name.encode("ascii") for name in names)
