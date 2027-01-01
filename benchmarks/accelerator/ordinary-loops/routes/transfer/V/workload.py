"""How many inspection starts can a workshop and a visiting inspector share?

Times are five-minute slots from opening. The workshop offers appointments
forward from its first free slot. The inspector works backwards from a last
visit before departure. Each calendar has n potential starts and can reserve
up to a quarter of them for preparation, capped at six appointments.

Cadences and offsets vary independently. Intervals fit the calendar's
ten-million-slot limit. On longer synthetic schedules both intervals are
one slot and n itself supplies the far endpoint of each calendar.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    spacing = max(1, min(8, 10**7 // max(1, n)))
    prep = min(6, n // 4)
    bay_gap = rng.randint(1, spacing)
    visit_gap = rng.randint(1, spacing)

    first = rng.randrange(bay_gap) + bay_gap * rng.randint(0, prep)
    closing = n * bay_gap
    last = max(0, n * visit_gap - rng.randrange(visit_gap))
    cutoff = visit_gap * rng.randint(0, prep)
    return first, closing, bay_gap, last, cutoff, -visit_gap


def total(first, closing, bay_step, last, cutoff, visit_step):
    slots = range(first, closing, bay_step)
    other = range(last, cutoff, visit_step)
    if len(slots) > len(other):
        slots, other = other, slots
    return sum(slot in other for slot in slots)


def check(first, closing, bay_step, last, cutoff, visit_step):
    """Verify each proposed visit against the bay's hours and cadence."""
    count = 0
    visit = last
    while visit > cutoff:
        if first <= visit < closing and (visit - first) % bay_step == 0:
            count += 1
        visit += visit_step
    return count
