"""Visitor places on a sequence of guided museum tours."""

SOURCE = (
    "sum((charter if slot_a*x*x + slot_b*x + slot_c == 0 else "
    "(gallery if room_a*x*x + room_b*x + room_c <= 0 else "
    "regular + (extra if wave_a*x*x + wave_b*x + wave_c > 0 else 0))) "
    "for x in range(n))"
)


def generate(seed, n):
    """Select two charter slots, a gallery run and a coach arrival window."""
    if not 0 <= n <= 10**15:
        raise ValueError("invalid number of departures")
    early = n * (5 + seed % 9) // 100
    late = n * (59 + seed % 17) // 100
    first = n * (34 + seed % 10) // 100
    last = n * (55 + seed % 13) // 100
    arrival = n * (15 + seed % 11) // 100
    departure = n * (72 + seed % 15) // 100
    return {
        "n": n,
        "charter": 24 + seed % 7,
        "gallery": 5 + seed % 4,
        "regular": 10 + seed % 5,
        "extra": 4 + (seed // 5) % 5,
        "slot_a": 1, "slot_b": -early - late, "slot_c": early * late,
        "room_a": 1, "room_b": -first - last, "room_c": first * last,
        "wave_a": -1, "wave_b": arrival + departure, "wave_c": -arrival * departure,
    }


def direct(params):
    n = params["n"]
    charter = params["charter"]
    gallery = params["gallery"]
    regular = params["regular"]
    extra = params["extra"]
    slot_a, slot_b, slot_c = params["slot_a"], params["slot_b"], params["slot_c"]
    room_a, room_b, room_c = params["room_a"], params["room_b"], params["room_c"]
    wave_a, wave_b, wave_c = params["wave_a"], params["wave_b"], params["wave_c"]
    return sum((charter if slot_a*x*x + slot_b*x + slot_c == 0 else
                (gallery if room_a*x*x + room_b*x + room_c <= 0 else
                 regular + (extra if wave_a*x*x + wave_b*x + wave_c > 0 else 0)))
               for x in range(n))
