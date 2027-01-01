"""Search fault reports from simulated train runs.

A test series exercises eight of ten fault families. Reviewers search the
whole catalogue, including the two inactive families, by fault description,
probe code, car number and temperature. Each run opens with a scheduled
fault, then mixes in other faults during different parts of the journey.
"""

from random import Random


# Code prefix, simulator message and typical probe reading in degrees Celsius.
FAULTS = (
    ("MTR", "Traction motor cooling lagged", 83),
    ("INV", "Inverter fan speed fell", 68),
    ("BRK", "Brake resistor cooled slowly", 119),
    ("AXL", "Axle bearing readings diverged", 48),
    ("AIR", "Compressor duty cycle ran long", 72),
    ("CAB", "Cab heater stayed on", 32),
    ("BAT", "Battery ventilation stopped", 39),
    ("TRF", "Transformer oil circulation dropped", 79),
    ("GBX", "Gearbox temperature rose quickly", 62),
    ("DRS", "Door motor current peaked", 45),
)
PHASES = ("departure", "acceleration", "coasting", "braking", "a station stop")


def _reading(tenths):
    return f"{tenths // 10}.{tenths % 10} °C"


def generate(seed, count, length, terms):
    rng = Random(seed)
    catalogue = rng.sample(FAULTS, len(FAULTS))
    active = catalogue[:-2]
    files = []
    for run in range(count):
        log = bytearray(f"Train simulator run {run + 1:04d}\n\n", "ascii")
        minute = 0
        for event in range(length // 64 + 1):
            fault = active[run % len(active)] if event == 0 else rng.choice(active)
            prefix, message, typical = fault
            car = rng.randint(1, 12)
            code = f"{prefix}-{rng.randint(1, 8):02d}"
            phase = rng.choice(PHASES)
            temp = _reading(10 * typical + rng.randint(-95, 95))
            minute += rng.randint(1, 4)
            paragraph = (
                f"At minute {minute}, car {car:02d} logged {code}. "
                f"{message} during {phase}. The probe reported {temp}.\n\n"
            ).encode("utf-8")
            if len(log) + len(paragraph) > length:
                break
            log.extend(paragraph)
        files.append(bytes(log).ljust(length))

    # Include descriptions from both the scheduled and inactive families.
    queries = [fault[1] for fault in catalogue[:2] + catalogue[-2:]]
    codes = [f"{p}-{i:02d}" for p, _, _ in catalogue for i in range(1, 9)]
    phrases = [f"{msg} during {part}" for _, msg, _ in catalogue for part in PHASES]
    queries.extend(rng.sample(codes, min(terms // 8, len(codes))))
    queries.extend(rng.sample(phrases, min(terms // 8, len(phrases))))
    remaining = terms - len(queries)
    for index in rng.sample(range(12 * len(codes)), remaining // 2):
        car, slot = divmod(index, len(codes))
        queries.append(f"car {car + 1:02d} logged {codes[slot]}")
    for tenths in rng.sample(range(200, 1300), terms - len(queries)):
        queries.append(_reading(tenths))
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("utf-8") for q in queries)
