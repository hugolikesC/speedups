"""Restore the current game and server on a tennis practice scoreboard."""

from random import Random
from struct import Struct


LABEL = "Tennis practice scoreboard after rallies and drill restarts"
POINT_A, POINT_B, START_A, START_B = 0, 1, 2, 3
SCORES = 18


def _point(state, winner):
    server, score = divmod(state, SCORES)
    next_game = (1 - server) * SCORES
    if score == 15:  # deuce
        return server * SCORES + 16 + winner
    if score >= 16:  # advantage
        if score == 16 + winner:
            return next_game
        return server * SCORES + 15
    left, right = divmod(score, 4)
    if winner == POINT_A:
        return next_game if left == 3 else state + 4
    return next_game if right == 3 else state + 1


def cases(seed):
    states = range(2 * SCORES)
    table = (
        bytes(_point(s, POINT_A) for s in states),
        bytes(_point(s, POINT_B) for s in states),
        bytes(len(states)),
        bytes([SCORES]) * len(states),
    )
    draw = Random(seed).random
    histories = []
    for _ in range(120):
        server = int(2 * draw())
        score = 0 if draw() < 0.4 else int(SCORES * draw())
        initial = server * SCORES + score
        chance_a = 0.4 + 0.2 * draw()
        events = bytearray()
        for _ in range(280 + int(121 * draw())):
            if draw() < 1 / 120:
                events.append(START_A if draw() < 0.5 else START_B)
                chance_a = 0.4 + 0.2 * draw()
            else:
                events.append(POINT_A if draw() < chance_a else POINT_B)
        histories.append((initial, bytes(events)))
    return {LABEL: (table, tuple(histories))}


def _four_points(table):
    """Compose the 16 possible four-rally runs for this call."""
    native = Struct("I")
    if native.size != 4:
        return {}
    # bytes.translate requires a 256-entry lookup. Only 0 through 35 are live.
    points = tuple(t.ljust(256, b"\0") for t in table[:2])
    pairs = [(bytes((a, b)), points[a].translate(points[b]))
             for a in (POINT_A, POINT_B) for b in (POINT_A, POINT_B)]
    return {native.unpack(x + y)[0]: first.translate(second)
            for x, first in pairs for y, second in pairs}


def special(label, table, histories):
    """Use the final drill start and replay the remaining rally buttons."""
    if not histories:
        return ()
    blocks = _four_points(table)
    serve_a, serve_b = table[START_A][0], table[START_B][0]
    results = []
    for initial, events in histories:
        # Only a B restart after the last A restart can supersede it.
        start = events.rfind(START_A) + 1
        later = events.rfind(START_B, start)
        if later >= 0:
            start = later + 1
            state = serve_b
        else:
            state = serve_a if start else initial

        count = len(events) - start
        if blocks and count >= 4:
            stop = len(events) - count % 4
            # Keys and input use the same native byte order.
            for word in memoryview(events)[start:stop].cast("I"):
                state = blocks[word][state]
            start = stop
        for event in events[start:]:
            state = table[event][state]
        results.append(state)
    return tuple(results)
