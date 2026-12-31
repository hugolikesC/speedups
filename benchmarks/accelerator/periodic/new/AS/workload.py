"""Account for GPU microseconds in a looping two-take preview."""

from itertools import cycle, islice
from random import Random


def _take(source, following, credit_a):
    # Each tick shows the old head. The two totals credit different takes.
    a = (credit_a, 0, 0, 1, 0, 0, 0)
    b = (1 - credit_a, 0, 0, 0, 1, 0, 0)
    for cost in source[3:]:
        yield (
            (0, 1, 0, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, cost),
            a, b, (0, 0, 0, 0, 0, 1, 0),
        )
    # The editor requests a seek after showing the last selected frame.
    # Both prefetched frames from the old source become discarded work.
    yield (
        (0, 0, 0, 0, 0, 0, following[0]),
        (0, 0, 0, 0, 0, 0, following[1]),
        (0, 0, 0, 0, 0, 0, following[2]),
        a, b, (0, 1, 1, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    """Build two fixed preview windows, each with two frames of lookahead."""
    # Decode one integer into a fixed sequence of choices without floats.
    bits = Random(0 if seed is None else seed).getrandbits(256)

    def pick(size):
        nonlocal bits
        bits, value = divmod(bits, size)
        return value

    def frames(length):
        cost = 3800 + pick(5201)
        costs = []
        for _ in range(length + 2):
            cost += pick(501) - 250
            costs.append(cost)
        return tuple(costs)

    na, nb = 3 + pick(3), 3 + pick(3)
    phase = pick(na + nb)
    src_a, src_b = frames(na), frames(nb)
    roster = tuple(_take(src_a, src_b, 1)) + tuple(_take(src_b, src_a, 0))

    # The editor opens its monitor partway through the second comparison.
    shown_a = sum(src_a[:na])
    shown_b = sum(src_b[:nb])
    discarded = sum(src_a[na:]) + sum(src_b[nb:])
    if phase < na:
        queue = src_a[phase:phase + 3]
        shown_a += sum(src_a[:phase])
    else:
        pos = phase - na
        queue = src_b[pos:pos + 3]
        shown_a += sum(src_a[:na])
        shown_b += sum(src_b[:pos])
        discarded += sum(src_a[na:])
    state = queue + (shown_a, shown_b, discarded)
    return state, roster[phase:] + roster[:phase], ticks


def direct(state, schedule, ticks):
    """Run one literal display and one refill or shift per tick."""
    if ticks == 0:
        return state
    head, next_up, last, a, b, wasted = state
    # A shift supplies only a new tail. A seek supplies three positive costs.
    events = ((s[3][0], s[0][-1], s[1][-1], s[2][-1]) for s in schedule)
    for take_a, first, second, third in islice(cycle(events), ticks):
        if take_a:
            a += head
        else:
            b += head
        if first:
            wasted += next_up + last
            head, next_up, last = first, second, third
        else:
            head, next_up, last = next_up, last, third
    return head, next_up, last, a, b, wasted
