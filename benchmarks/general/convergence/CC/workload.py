"""Restore a transit vehicle's displayed load from ticket reader events."""

from random import Random


_LABEL = "Transit vehicle load from single and group ticket scans"
_MAX_LOAD = 180
_PARTY_SIZES = (1, 1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6, 7, 8)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    table = []
    for direction in (1, -1):
        for size in range(1, 9):
            delta = direction * size
            table.append(bytes(min(_MAX_LOAD, max(0, load + delta))
                               for load in range(_MAX_LOAD + 1)))

    journeys = []
    for _ in range(32):
        initial = 80 + draw(61)
        events = bytearray()
        for _ in range(20 + draw(9)):
            # Busy stops see comparable outgoing and incoming passenger flows.
            volume = 32 + draw(33)
            for direction in (8, 0):
                singles = volume + draw(13) - 6
                events.extend(bytes((direction,)) * singles)
                # Brief overlap between readers, including group tickets.
                for _ in range(2 + draw(5)):
                    base = direction if draw(4) else 8 - direction
                    size = _PARTY_SIZES[draw(len(_PARTY_SIZES))]
                    events.append(base + size - 1)
        journeys.append((initial, bytes(events)))
    return {_LABEL: (tuple(table), tuple(journeys))}


def special(label, table, histories):
    """Eight consecutive single scans have the effect of one group of eight."""
    answers = []
    for state, events in histories:
        grouped = events.replace(b"\x00" * 8, b"\x07").replace(b"\x08" * 8, b"\x0f")
        for event in grouped:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)
