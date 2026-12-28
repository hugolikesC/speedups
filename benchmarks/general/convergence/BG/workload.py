"""Recover the direction and paper feed positions of shuttle ticket dispensers."""

from random import Random


_LABEL = "Shuttle direction and ticket strip positions"
_SINGLE, _PAIR, _RETURN, _TURN, _RELOAD = 0, 1, 2, 3, 4


def _transition(event, state):
    direction, slots = divmod(state, 100)
    outbound, inbound = divmod(slots, 10)
    if event == _RELOAD:
        return 0
    if event == _TURN:
        direction ^= 1
    elif event == _RETURN:
        outbound += 1
        inbound += 1
    else:
        quantity = 2 if event == _PAIR else 1
        if direction:
            inbound += quantity
        else:
            outbound += quantity
    return direction * 100 + (outbound % 10) * 10 + inbound % 10


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    table = tuple(bytes(_transition(event, state) for state in range(200))
                  for event in range(5))
    histories = []
    for _ in range(48 + pick(6)):
        initial = pick(200)
        tape = bytearray()
        blocks = 2 + pick(2)
        for block in range(blocks):
            if block:
                tape.append(_RELOAD if pick(2) else _TURN)
            # Changes of stock happen at home. The log can end at either terminal.
            first = initial // 100 if block == 0 else 0
            legs = 20 + (pick(8) if block == blocks - 1 else 2 * pick(4) + first)
            for leg in range(legs):
                if leg:
                    tape.append(_TURN)
                returns = 8 if (first + leg) % 2 else 25
                for _ in range(18 + pick(16)):
                    sale = pick(100)
                    if sale < returns:
                        tape.append(_RETURN)
                    elif sale < returns + 15:
                        tape.append(_PAIR)
                    else:
                        tape.append(_SINGLE)
        histories.append((initial, bytes(tape)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Count coupons by direction within the final stock load."""
    turn = bytes((_TURN,))
    reset = table[_RELOAD][0]
    answers = []
    for state, events in histories:
        start = events.rfind(_RELOAD) + 1
        if start:
            state = reset
            events = events[start:]
        direction, slots = divmod(state, 100)
        outbound, inbound = divmod(slots, 10)
        legs = events.split(turn)
        # Empty legs count too. The first leg uses the initial direction.
        out = b''.join(legs[direction::2])
        back = b''.join(legs[1 - direction::2])
        both = events.count(_RETURN)
        outbound += out.count(_SINGLE) + 2 * out.count(_PAIR) + both
        inbound += back.count(_SINGLE) + 2 * back.count(_PAIR) + both
        direction ^= (len(legs) - 1) & 1
        answers.append(direction * 100 + (outbound % 10) * 10 + inbound % 10)
    return tuple(answers)
