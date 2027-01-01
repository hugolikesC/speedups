"""Count seconds spent cleaning a powder coating booth over n batch transitions.

A line may run trial batches before repeating a production schedule. Orders
of the same colour share a setup. Each change of colour takes a fixed number
of seconds for this booth, including a change at the end of a rotation.
The starting batch is already loaded, so zero transitions cost nothing.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    palette = rng.randint(2, 8)
    trials = rng.randrange(7)
    schedule = [rng.randrange(palette) for _ in range(trials)]
    for _ in range(rng.randint(1, 20)):
        shade = rng.randrange(palette)
        schedule.extend([shade] * rng.randint(1, 6))

    # Batch IDs are assigned independently of production order.
    order = list(range(len(schedule)))
    rng.shuffle(order)
    links = [0] * len(order)
    colours = [0] * len(order)
    for batch, following, shade in zip(order, order[1:] + [order[trials]], schedule):
        links[batch] = following
        colours[batch] = shade
    clean_seconds = 30 * rng.randint(4, 24)
    return n, order[0], links, colours, clean_seconds


def total(n, initial, links, colours, clean_seconds):
    seconds = 0
    batch = initial
    for step in range(n):
        following = links[batch]
        if colours[following] != colours[batch]:
            seconds += clean_seconds
        batch = following
    return seconds


def check(n, initial, links, colours, clean_seconds):
    """Count adjacent colour changes in the trials and one complete rotation."""
    seen = {}
    shades = []
    batch = initial
    while batch not in seen:
        seen[batch] = len(shades)
        shades.append(colours[batch])
        batch = links[batch]

    start = seen[batch]
    shades.append(colours[batch])  # Include the closing transition.
    changes = [a != b for a, b in zip(shades, shades[1:])]
    if n < start:
        return clean_seconds * sum(changes[:n])
    rounds, tail = divmod(n - start, len(changes) - start)
    return clean_seconds * (rounds * sum(changes[start:]) + sum(changes[:start + tail]))
