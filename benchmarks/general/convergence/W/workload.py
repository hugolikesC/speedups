"""Find the occupied line count on the last page of each catalogue volume."""

from random import Random


_CAPACITY = 48
_TALLEST = 36


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    table = tuple(
        bytes(used + height if used + height <= _CAPACITY else height
              for used in range(_CAPACITY + 1))
        for height in range(1, _TALLEST + 1)
    )

    histories = []
    for _ in range(12):
        initial = pick(_CAPACITY + 1)
        blocks = bytearray()
        for _ in range(168 + pick(48)):
            lines = 1 + pick(4)
            # Keep each family heading together with its first listing.
            blocks.append(lines + 3 - 1)
            for _ in range(18 + pick(17)):
                extra = 1 + pick(2) if pick(5) == 0 else 0
                blocks.append(lines + extra - 1)
            if pick(3) == 0:
                # A dimension drawing and caption occupy 12 to 36 lines.
                blocks.append(12 + pick(25) - 1)
        histories.append((initial, bytes(blocks)))
    return {'catalogue-pagination': (table, tuple(histories))}


def special(label, table, histories):
    """Track where adjacent page fills can still give different answers."""
    capacity = len(table[0]) - 1
    full = (1 << capacity) - 1
    # Each row gives its block height at starting fill zero.
    moves = tuple((row[0], (1 << row[0]) - 1, 1 << (capacity - row[0]))
                  for row in table)

    answers = []
    for state, events in histories:
        cuts = full
        # Bound speculative work on regular lists that keep their page phase.
        n = len(events)
        for i in range(n - 1, n - 1 - n // 8, -1):
            height, dropped, wrap = moves[events[i]]
            remaining = cuts >> height
            if not remaining:
                # The suffix agrees on every possible fill after this block.
                state = height
                events = events[i + 1:]
                break
            cuts = remaining | wrap if cuts & dropped else remaining

        for code in events:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)
