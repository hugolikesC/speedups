"""Find the next print position after appending prewrapped catalogue entries."""

from random import Random


_LABEL = "Next line in a two-column duplex parts catalogue"
_PERIOD = 2 * 2 * 54  # sides, columns per side, lines per column


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Each byte is a line count. A row is the rotated list of cursor positions.
    positions = bytes(range(_PERIOD))
    table = []
    for lines in range(256):
        offset = lines % _PERIOD
        table.append(positions[offset:] + positions[:offset])

    histories = []
    for _ in range(24):
        initial = pick(_PERIOD)
        runs = bytearray()
        for _ in range(600 + pick(301)):
            if pick(20) == 0:
                runs.append(1 + pick(2))  # subgroup heading
            if pick(4) == 0:
                runs.append(0)  # index anchor with no printed lines
            runs.append(2 if pick(8) == 0 else 1)  # part name
            runs.append(1 + pick(5))  # description
            if pick(4) == 0:
                runs.append(1 + pick(4))  # optional specification lines
            runs.append(1)  # inter-entry spacing
        histories.append((initial, bytes(runs)))
    return {_LABEL: (tuple(table), tuple(histories))}


def special(label, table, histories):
    """All transitions in this application advance by their event code."""
    period = len(table[0])
    return tuple(sum(events, initial) % period for initial, events in histories)
