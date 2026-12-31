"""Endpoint trim changes between two aligned microphone recordings."""


def generate(seed, n):
    """Select two linear trim ramps in hundredths of a decibel."""
    outgoing_start = -120 + 5 * (seed & 31)
    incoming_start = -100 + 5 * ((seed >> 5) & 31)
    outgoing_step = 2 + ((seed >> 10) & 7)
    incoming_step = 3 + ((seed >> 13) & 7)
    if seed & (1 << 16):
        outgoing_step = -outgoing_step
    if seed & (1 << 17):
        incoming_step = -incoming_step

    finish = ("var", 0)
    begin = ("var", 1)
    incoming = ("+", incoming_start, ("*", incoming_step, finish))
    outgoing = ("+", outgoing_start, ("*", outgoing_step, begin))
    change = ("-", incoming, outgoing)
    return ((n,), (1, 1)), ("*", change, change)


def direct(bounds, expr):
    """Visit each transition, updating the outgoing trim one marker at a time."""
    _, incoming, outgoing = expr[1]
    initial_gap = incoming[1] - outgoing[1]
    incoming_step = incoming[2][1]
    outgoing_step = outgoing[2][1]
    total = 0
    for finish in range(bounds[0][0]):
        gap = initial_gap + incoming_step * finish
        for begin in range(finish + 1):
            total += gap * gap
            gap -= outgoing_step
    return total
