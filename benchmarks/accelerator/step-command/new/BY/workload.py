"""Book-days and handling counts for rotating library displays."""

from random import Random


def _schedule(weekdays, weekend):
    change_entrance = (
        (0, 0, 1, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0),
        (weekdays, 0, 0, 1, 0, 0, 0),
        (0, weekdays, 0, 0, 1, 0, 0),
        (1, 0, 1, 0, 0, 1, 0),
    )
    change_reading_room = (
        (1, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0),
        (weekend, 0, 0, 1, 0, 0, 0),
        (0, weekend, 0, 0, 1, 0, 0),
        (0, 1, 1, 0, 0, 1, 0),
    )
    return change_entrance, change_reading_room


def generate(seed, ticks):
    """Choose the opening displays, earlier ledger totals and open days."""
    draw = Random(seed).getrandbits
    entrance = 12 + draw(3)
    reading = 20 + draw(3)
    cart = 8 + draw(2)
    entrance_days = 3400 + draw(12)
    reading_days = 4100 + draw(12)
    moved = 2000 + draw(11)
    state = entrance, reading, cart, entrance_days, reading_days, moved
    return state, _schedule(4 + draw(1), 1 + draw(1)), ticks


def direct(state, schedule, ticks):
    entrance, reading, cart, entrance_days, reading_days, moved = state
    weekdays = schedule[0][3][0]
    weekend = schedule[1][3][0]
    while ticks:
        entrance_days += weekdays * entrance
        reading_days += weekdays * reading
        moved += entrance + cart
        entrance, cart = cart, entrance
        ticks -= 1
        if not ticks:
            break

        entrance_days += weekend * entrance
        reading_days += weekend * reading
        moved += reading + cart
        reading, cart = cart, reading
        ticks -= 1
    return entrance, reading, cart, entrance_days, reading_days, moved
