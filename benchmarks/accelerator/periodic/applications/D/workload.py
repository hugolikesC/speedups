"""Business-day dispatch of office mail and registered packets."""

from itertools import cycle, islice
from random import Random


def _arrivals(draw, base):
    letters = base + draw(5)
    letter_pages = letters + draw(4)
    packets = 8 + draw(4)
    contents = 2 * packets + draw(5)
    return letters, letter_pages, packets, contents


def _day(arrivals, pickup):
    letters, letter_pages, packets, contents = arrivals
    keep = 1 - pickup
    return (
        (0, 0, 0, 0, 0, 0, letters),
        (0, 0, 0, 0, 0, 0, letter_pages),
        (0, 0, keep, 0, 0, 0, packets),
        (0, 0, 0, keep, 0, 0, contents),
        (1, 0, pickup, 0, 1, 0, 0),
        (0, 1, pickup, pickup, 0, 1, 0),
    )


def generate(seed, ticks):
    """Return opening trays, a Monday to Friday schedule and the horizon."""
    draw = Random(seed).getrandbits
    opening = _arrivals(draw, 56)
    sent = 250 + draw(10)
    pages = 2 * sent + draw(8)
    state = opening + (sent, pages)
    schedule = tuple(_day(_arrivals(draw, base), int(day in (1, 4)))
                     for day, base in enumerate((64, 39, 42, 46, 56)))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Dispatch from the opening trays, then file today's incoming mail."""
    if not ticks:
        return state
    letters, letter_pages, packets, contents, sent, pages = state
    days = ((a[-1], b[-1], c[-1], d[-1], dispatch[2])
            for a, b, c, d, dispatch, _ in schedule)
    for new_letters, new_pages, new_packets, new_contents, pickup in islice(cycle(days), ticks):
        if pickup:
            sent += letters + packets
            pages += letter_pages + contents + packets
            packets = new_packets
            contents = new_contents
        else:
            sent += letters
            pages += letter_pages
            packets += new_packets
            contents += new_contents
        letters = new_letters
        letter_pages = new_pages
    return letters, letter_pages, packets, contents, sent, pages
