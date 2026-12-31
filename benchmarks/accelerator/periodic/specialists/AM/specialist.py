"""Exact endpoint for the three-stroke grain and premix schedule."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    a, b, c = schedule
    ga, pa = a[0][-1], a[2][-1]
    if ticks == 1:
        return ga, state[0], state[2] + pa, state[3], state[4] + state[1], state[5]
    gb, pb = b[0][-1], b[2][-1]
    if ticks == 2:
        return gb, ga, pb, state[2] + pa, state[4] + state[1] + state[0] + state[3], state[5]

    cycles, tail = divmod(ticks, 3)
    gc = c[0][-1]
    hopper = pb + c[2][-1]
    premix = pa + hopper

    # After the first discharge the original premix hopper is still in
    # the cup. After the second all five live inventories repeat.
    if cycles == 1:
        cup = state[2] + pa
        packed = sum(state) - state[2]
    else:
        cup = premix
        incoming = ga + gb + gc + premix
        packed = sum(state) + (cycles - 1) * incoming - hopper

    # Neither of the two possible trailing strokes changes the packer.
    if tail == 0:
        return gc, gb, hopper, cup, ga, packed
    if tail == 1:
        return ga, gc, premix, cup, ga + gb, packed
    return gb, ga, pb, premix, ga + gb + gc + cup, packed
