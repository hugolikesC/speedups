"""Exact snapshot of the thermal transfer printer after any number of batches."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    items, cartons, done_items, done_cartons, ribbon, travel, dots = state
    first = schedule[0]
    pitch = first[4][0]
    rates = first[6]
    # Only the first print draws from the supplied queue. All later batches
    # print arrivals recorded by the immediately preceding phase.
    dots += ((items - done_items) * rates[0]
             + (cartons - done_cartons) * rates[1] + ticks * rates[-1])

    period = len(schedule)
    cycles, tail = divmod(ticks - 1, period)
    for i in range(period if cycles else tail):
        arrival = schedule[i]
        units, boxes = arrival[0][-1], arrival[1][-1]
        if cycles:
            copies = cycles + (i < tail)
            units *= copies
            boxes *= copies
        rates = schedule[(i + 1) % period][6]
        items += units
        cartons += boxes
        dots += units * rates[0] + boxes * rates[1]

    # Items and cartons now count completed labels. Each tick also uses
    # one proof label and the final registered batch is still waiting.
    feed = (items - done_items + cartons - done_cartons + ticks) * pitch
    queued = schedule[tail]
    return (items + queued[0][-1], cartons + queued[1][-1], items, cartons,
            ribbon + feed, travel + feed + ticks * (first[5][-1] - pitch), dots)
