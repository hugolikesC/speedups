"""Recover conveyor phase and destination lane for parcels in transit."""

from random import Random


_LABEL = "Warehouse parcel position and sorting lane"
_TICK, _FOUR, _BACK, _ALIGN = 0, 1, 2, 3
_MIRROR, _INTERLEAVE = 4, 5
_DIVERT = 6
_ASSIGN = 14


def _transition(event, state):
    phase, lane = divmod(state, 8)
    if event == _TICK:
        phase += 1
    elif event == _FOUR:
        phase += 4
    elif event == _BACK:
        phase -= 1
    elif event == _ALIGN:
        phase = 0
    elif event == _MIRROR:
        lane = 7 - lane
    elif event == _INTERLEAVE:
        lane = 2 * (lane % 4) + lane // 4
    elif event < _ASSIGN:
        if lane == event - _DIVERT:
            lane ^= 1
    else:
        lane = event - _ASSIGN
    return (phase % 32) * 8 + lane


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    table = tuple(bytes(_transition(e, s) for s in range(256))
                  for e in range(_ASSIGN + 8))
    histories = []
    for _ in range(80 + pick(8)):
        initial = pick(256)
        events = bytearray()
        for leg in range(6 + pick(6)):
            if leg:
                events.append(_MIRROR if pick(2) else _INTERLEAVE)
            if pick(5) == 0:
                events.append(_ALIGN)
            if pick(8) == 0:
                events.append(_ASSIGN + pick(8))
            if pick(5) == 0:
                events.append(_DIVERT + pick(8))
            # Encoders send a mix of single ticks and four-tick packets.
            # An occasional belt jog backs up one tick.
            for _ in range(72 + pick(48)):
                packet = pick(100)
                events.append(_TICK if packet < 70 else _FOUR if packet < 99 else _BACK)
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Count motion after the last alignment and replay lane changes in order."""
    answers = []
    motion = bytes((_TICK, _FOUR, _BACK, _ALIGN))
    for initial, events in histories:
        start = events.rfind(_ALIGN) + 1
        phase = 0 if start else initial >> 3
        phase += (events.count(_TICK, start) + 4 * events.count(_FOUR, start)
                  - events.count(_BACK, start))

        # The low three bits give the lane. A lane event preserves phase,
        # so indexing its table row with a zero-phase state yields a lane.
        lane = initial & 7
        for event in events.translate(None, motion):
            lane = table[event][lane]
        answers.append(((phase & 31) << 3) | lane)
    return tuple(answers)
