"""Track reserved lunch portions through kitchen prep and staggered service."""

from random import Random


def _slot(plates, boxes, seat, collect):
    keep_plates = 1 - seat
    keep_boxes = 1 - collect
    return (
        (0, 0, 0, 0, 0, 0, 0, 0, plates),
        (0, 0, 0, 0, 0, 0, 0, 0, boxes),
        (0, 1, 0, 0, 0, 0, 0, 0, 0),
        (keep_plates, 0, 0, keep_plates, 0, 0, 0, 0, 0),
        (0, 0, keep_boxes, 0, keep_boxes, 0, 0, 0, 0),
        (seat, 0, 0, seat, 0, 1, 0, 0, 0),
        (0, 0, collect, 0, collect, 0, 1, 0, 0),
        (0, 0, 0, 5, 5, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    """Open a reporting window during service with a repeating order book."""
    draw = Random(seed).getrandbits
    room_base = 3 + draw(2)
    courier_base = 2 + draw(2)

    # Plating and box prep, sealing, pass and shelf, then three totals.
    state = (
        room_base + draw(3), courier_base + draw(3), courier_base + draw(3),
        room_base + draw(3), courier_base + draw(3), 0, 0, 0,
    )
    # The dining room takes plates every ten minutes. The first courier
    # departs one slot later and subsequent couriers run fifteen minutes apart.
    waves = ((1, 0), (0, 1), (1, 0), (0, 0), (1, 1), (0, 0))
    schedule = tuple(
        _slot(room_base + draw(3), courier_base + draw(3), seat, collect)
        for seat, collect in waves
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Apply each five-minute slot with the fixed kitchen routing rules."""
    if not ticks:
        return state
    plates, boxes, sealing, counter, shelf, served, sent, waiting = state
    slots = tuple((s[0][-1], s[1][-1], s[5][0], s[6][2]) for s in schedule)
    period = len(slots)
    while ticks:
        batch = slots if ticks >= period else slots[:ticks]
        for next_plates, next_boxes, seat, collect in batch:
            waiting += 5 * (counter + shelf)
            counter += plates
            shelf += sealing
            if seat:
                served += counter
                counter = 0
            if collect:
                sent += shelf
                shelf = 0
            sealing = boxes
            plates = next_plates
            boxes = next_boxes
        ticks -= len(batch)
    return plates, boxes, sealing, counter, shelf, served, sent, waiting
