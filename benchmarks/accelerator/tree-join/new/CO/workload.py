"""Equipment demand by rehearsal room across a music school's booking ledger."""

from random import Random


def generate(seed, n):
    """Build a schedule containing n reserved half-hour periods."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer n from 1 through 8192")
    rng = Random(seed)

    # Each building has up to four rooms. Upstairs deliveries carry extra work.
    rooms = tuple(
        (1 + (room % 2), room // 4, room, room % 2)
        for room in range((n + 239) // 240)
    )
    # Three sizes in each of four instrument families.
    instruments = tuple(
        (2 if kind % 3 == 2 else 1, kind // 3, kind % 3, kind)
        for kind in range(min(12, n))
    )
    entries = []
    periods = []
    gear = []
    day = 0
    booking = 0
    while len(periods) < n:
        for _, _, room, _ in rooms:
            if len(periods) == n:
                break
            slot = rng.randrange(18, 22)
            close = rng.randrange(38, 43)
            while slot < close and len(periods) < n:
                duration = min(
                    rng.choice((2, 2, 2, 3, 3, 4, 4, 6)),
                    close - slot,
                    n - len(periods),
                )
                periods.extend((1, day, t, booking) for t in range(slot, slot + duration))

                # A hold reserves space. A reversal offsets a prior confirmation.
                status = rng.randrange(20)
                entries.append((0 if status < 2 else 1, room, booking, 0))
                if status == 2 and duration > 1:
                    entries.append((-1, room, booking, 1))

                count = min(duration, rng.choice((1, 1, 1, 2, 2, 3, 4)))
                for line, kind in enumerate(rng.sample(range(len(instruments)), count)):
                    units = 2 if rng.randrange(5) == 0 else 1
                    gear.append((units, booking, kind, line))
                slot += duration + rng.choice((0, 0, 0, 1, 1, 2))
                booking += 1
        day += 1

    # Time of day repeats across rooms and days. Peak demand starts at 5 pm.
    rates = tuple(
        (2 if slot >= 34 else 1, slot, 30 * slot, 30 * (slot + 1))
        for slot in sorted({row[2] for row in periods})
    )
    tables = (rooms, tuple(entries), tuple(periods), tuple(gear), rates, instruments)
    edges = (
        (0, 2, 1),  # room to booking entries
        (1, 2, 3),  # booking to periods
        (1, 2, 1),  # booking to instrument requests
        (2, 2, 1),  # period to time of day
        (3, 2, 3),  # instrument request to catalogue
    )
    return tables, edges, 2
