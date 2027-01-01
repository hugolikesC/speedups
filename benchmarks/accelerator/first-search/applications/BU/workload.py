"""Find unit labels in fixed-size excerpts from synthetic cycling logs.

An importer checks which spellings of each metric it needs to support.
Each ride uses a consistent export format. About two thirds of the search
terms come from formats used in the batch. The rest are alternative unit
spellings or bracket styles from formats left out of that batch.
"""

from random import Random


_LAYOUTS = ("{} [{}]", "{}[{}]", "{} ({})", "{}({})")
_TIME = ("s", "sec", "secs", "seconds", "s.", "second", "Sec", "SEC")
_DISTANCE = ("m", "metres", "meters", "m.", "metre", "meter", "mtrs", "M")
_SPEED = ("km/h", "kph", "km/hr", "km per hour", "kmh", "km/hour", "KPH", "KM/H")
_POWER = ("W", "watts", "w", "watt", "Watts", "Watt", "WATTS", "WATT")
_CADENCE = (
    "rpm", "rev/min", "revs/min", "r/min", "r.p.m.", "rev per min", "RPM", "turns/min",
)
_PULSE = (
    "bpm", "beats/min", "beat/min", "beats per minute",
    "b.p.m.", "beats per min", "BPM", "beats/minute",
)
_FIELDS = (
    ("duration", _TIME), ("distance", _DISTANCE),
    ("mean speed", _SPEED), ("peak speed", _SPEED),
    ("mean power", _POWER), ("peak power", _POWER),
    ("mean cadence", _CADENCE), ("peak cadence", _CADENCE),
    ("mean heart rate", _PULSE), ("peak heart rate", _PULSE),
)


def _interval(rng):
    seconds = rng.choice((30, 45, 60, 90, 120, 180))
    speed = rng.randint(18, 42)
    metres = (seconds * speed * 5 + 9) // 18
    watts = 5 * speed + rng.randint(0, 95)
    cadence = rng.randint(62, 104)
    pulse = rng.randint(110, 166)
    return (
        seconds, metres, speed, speed + rng.randint(1, 9),
        watts, watts + rng.randint(8, 150),
        cadence, cadence + rng.randint(1, 15),
        pulse, pulse + rng.randint(1, 12),
    )


def generate(seed, count, length, terms):
    rng = Random(seed)
    formats = [
        tuple(layout.format(field, units[style]) for field, units in _FIELDS)
        for layout in _LAYOUTS for style in range(len(_TIME))
    ]
    rng.shuffle(formats)
    used = min(count, 20)
    files = []
    for ride in range(count):
        # Include each active format once, then favour common exporters.
        source = ride if ride < used else min(rng.randrange(used), rng.randrange(used))
        labels = formats[source]
        record = bytearray(f"Indoor cycling | ride {ride + 1:04d}\n", "ascii")
        for lap in range(1, length + 1):
            values = _interval(rng)
            fields = " | ".join(f"{label}={v}" for label, v in zip(labels, values))
            record.extend(f"lap {lap:03d} | {fields}\n".encode("ascii"))
            if len(record) >= length:
                break
        files.append(bytes(record[:length]))

    current = [label for labels in formats[:used] for label in labels]
    alternate = [label for labels in formats[used:] for label in labels]
    wanted = min(len(current), terms * 2 // 3)
    queries = rng.sample(current, wanted) + rng.sample(alternate, terms - wanted)
    rng.shuffle(queries)
    return tuple(files), tuple(label.encode("ascii") for label in queries)
