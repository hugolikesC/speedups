"""Short integer schedules with large, nearly cancelling products."""


def _shears(gain, offset):
    horizontal = ((1, gain, offset), (0, 1, 0))
    vertical = ((1, 0, 0), (gain, 1, -offset))
    forward = (horizontal, vertical) * 3 + (horizontal,)
    backward = tuple(
        ((1, -top[1], -top[2]), (-bottom[0], 1, -bottom[2]))
        for top, bottom in reversed(forward)
    )
    return forward, backward


def _fan(gain):
    # Each right channel stays one unit above its left partner.
    initial = tuple(range(-8, 8))
    load = tuple((0,) * 16 + (x,) for x in (*range(1, 9), *range(2, 10)))
    pump = tuple((0,) * i + (gain,) + (0,) * (15 - i) +
                 (0 if i < 8 else 1 - gain,) for i in range(16))
    combine = tuple((w,) * 8 + (-w,) * 8 + (gain - 1,)
                    for w in range(125000, 124984, -1))
    return initial, (load,) + (pump,) * 14 + (combine,)


def _pipeline(gain):
    # Twelve delay positions feed two complementary registers and a total.
    state = (1,) + (0,) * 12 + (1, 0)
    boost = tuple((0,) * i + (gain,) + (0,) * (14 - i) +
                  (1 - gain if i == 13 else 0,) for i in range(14))
    boost += ((0,) * 14 + (1, 0),)
    move = [(0,) * 16]
    for i in range(12):
        move.append((0,) * i + (1,) + (0,) * (15 - i))
    move.append((0,) * 11 + (-1, 0, 0, 0, 1))
    move.append((0,) * 12 + (gain, gain, 1, 1 - gain))
    return state, (boost,) * 15 + (tuple(move),)


def cases():
    gain = 1_000_000
    m = gain - 1

    load = ((0, 0, 1), (0, 0, 0))
    amplify = ((-m, 0, 0), (0, -m, -gain))
    read = ((1, -1, 0), (-gain, gain, m))
    yield "residue", (-13, 8), (load,) + (amplify,) * 14 + (read,), 16

    involution = ((m, m - 1, m), (-gain, -m, -1))
    yield "involution", (-gain, 3), (involution,), 255

    forward, backward = _shears(gain, 37)
    yield "unwind", (7, -3), forward + backward, 223

    forward, backward = _shears(gain, 0)
    quarter_turn = ((0, -1, 0), (1, 0, 0))
    yield "quarter", (13, -11), forward + (quarter_turn,) + backward, 210

    direction = (1, 1, -1, -1, 1, -1)
    weights = (m, -m, m, -m, m, m)
    offsets = (gain, -gain, 1, -1, -3, 4)
    dense = tuple(
        tuple(a * b + int(i == j) for j, b in enumerate(weights)) + (offsets[i],)
        for i, a in enumerate(direction)
    )
    yield "dense", (3, -2, 1, 7, -5, 11), (dense,), 251

    state, schedule = _fan(gain)
    yield "fan", state, schedule, 48

    state, schedule = _pipeline(gain)
    yield "crest", state, schedule, 207
    yield "collapse", state, schedule, 208
