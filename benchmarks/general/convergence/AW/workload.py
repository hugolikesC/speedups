"""Final legal-delivery breakdown for a cricket scoreboard."""

from bisect import bisect_right
from itertools import combinations_with_replacement
from math import comb
from random import Random


_LABEL = "Cricket over scoreboard"
_DOT, _RUNS, _BOUNDARY, _WICKET, _EXTRA = 0, 1, 2, 3, 4


def _table():
    # A sorted tuple of outcome codes represents the four displayed counts.
    states = tuple(outcomes for n in range(7)
                   for outcomes in combinations_with_replacement(range(4), n))
    ids = {outcomes: i for i, outcomes in enumerate(states)}
    table = []
    for event in range(4):
        successors = []
        for outcomes in states:
            if len(outcomes) == 6:
                outcomes = ()
            successors.append(ids[tuple(sorted(outcomes + (event,)))])
        table.append(bytes(successors))
    table.append(bytes(range(len(states))))
    return tuple(table)


def cases(seed):
    random = Random(seed).random
    table = _table()

    def draw(n):
        return int(random() * n)

    def shot():
        roll = draw(100)
        if roll < 45:
            return _DOT
        return _RUNS if roll < 86 else _BOUNDARY

    histories = []
    for i in range(120):
        if i < 32:
            # Live catch-up since the last published snapshot.
            balls = draw(9)
            occupied = draw(7)
        else:
            # Archived innings and occasional partial-feed checkpoints.
            balls = 220 + draw(81) if i < 64 else 480 + draw(421)
            occupied = draw(7) if draw(5) == 0 else 0
        initial = prior_wickets = 0
        for _ in range(occupied):
            outcome = _WICKET if draw(50) == 0 else shot()
            prior_wickets += outcome == _WICKET
            initial = table[outcome][initial]

        stream = bytearray()
        wickets = int(draw(50) < balls) if i < 32 else min(9 - prior_wickets, 2 + draw(8))
        for left in range(balls, 0, -1):
            if draw(100) < 3:
                stream.append(_EXTRA)
            if draw(left) < wickets:
                stream.append(_WICKET)
                wickets -= 1
            else:
                stream.append(shot())
        histories.append((initial, bytes(stream)))

    for i in range(len(histories) - 1, 0, -1):
        j = draw(i + 1)
        histories[i], histories[j] = histories[j], histories[i]
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    # First state ID for each nonempty phase, from the multiset counts.
    starts = tuple(comb(n + 3, 4) for n in range(1, 7))
    answers = []
    for state, events in histories:
        if len(events) <= 6:
            for event in events:
                state = table[event][state]
        else:
            legal = len(events) - events.count(_EXTRA)
            if legal:
                total = legal + bisect_right(starts, state)
                if total > 6:
                    state = 0
                    legal = (total - 1) % 6 + 1
                # Within one over the four counters commute.
                for event in reversed(events):
                    if event != _EXTRA:
                        state = table[event][state]
                        legal -= 1
                        if legal == 0:
                            break
        answers.append(state)
    return tuple(answers)
