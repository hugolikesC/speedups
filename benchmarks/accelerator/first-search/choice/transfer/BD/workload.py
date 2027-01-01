"""Audit the route codes shown in a bus depot's destination sign tests.

Each controller log groups ordinary displays with occasional special
services. The audit includes assigned and unused suffixes on the same
fictional routes. Brackets keep a night route such as [42N] distinct
from its night express counterpart [42NX].
"""

from random import Random


STOPS = (
    "AMBER WHARF", "COPPER ARCH", "SILVER MILL", "MOSS MARKET",
    "FERN SQUARE", "OPAL BRIDGE", "GRANITE BAY", "WILLOW PARK",
    "IVY QUAY", "PINE CRESCENT", "LANTERN HILL", "CLOVER CROSS",
)
SERVICES = (
    ("X", "EXPRESS"), ("N", "NIGHT"), ("NX", "NIGHT EXPRESS"),
    ("S", "SHORT TURN"), ("F", "FERRY LINK"), ("P", "PEAK ONLY"),
    ("L", "LIMITED"), ("R", "RELIEF"), ("W", "WEEKEND"),
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    records = length // 64
    groups = count * ((records + 7) // 8)
    # Rotate through three special services per route before repeating.
    routes = rng.sample(range(10, 1000), min(300, groups // 3))
    schedule = []
    assigned = []
    unused = []
    for route in routes:
        ends = rng.sample(STOPS, 2)
        choices = rng.sample(SERVICES, len(SERVICES))
        for suffix, service in choices[:3]:
            code = f"[{route}{suffix}]"
            assigned.append(code)
            schedule.append((route, ends, code, service))
        unused.extend(f"[{route}{suffix}]" for suffix, _ in choices[3:])
    rng.shuffle(schedule)

    files = []
    first_controller = rng.randint(1000, 8000)
    turn = 0
    for controller in range(first_controller, first_controller + count):
        log = bytearray()
        for start in range(0, records, 8):
            route, ends, special, service = schedule[turn % len(schedule)]
            turn += 1
            stop = min(start + 8, records)
            test = rng.randrange(start, stop)
            for i in range(start, stop):
                code, label = (special, service) if i == test else (f"[{route}]", "LOCAL")
                line = f"C{controller} {i + 1:04d} FRONT {code:<7} {ends[i % 2]:<16} {label}"
                log.extend(line.encode("ascii").ljust(63) + b"\n")
        files.append(bytes(log).ljust(length))

    active = min(len(assigned), 5 * terms // 8)
    queries = rng.sample(assigned, active)
    queries.extend(rng.sample(unused, terms - active))
    rng.shuffle(queries)
    return tuple(files), tuple(code.encode("ascii") for code in queries)
