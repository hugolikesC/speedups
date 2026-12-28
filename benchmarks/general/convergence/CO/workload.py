"""Reconstruct the serving panel on a volleyball practice scoreboard."""

from random import Random


_LABEL = "Volleyball serving order after rally scoring and lineup adjustments"


def _step(state, event):
    dials, serving = divmod(state, 2)
    home, away = divmod(dials, 6)
    if event < 2:
        if serving != event:
            if event == 0:
                home += 1
            else:
                away += 1
        serving = event
    elif event < 4:
        serving = event - 2
    elif event == 4:
        home += 1
    elif event == 5:
        home -= 1
    elif event == 6:
        away += 1
    else:
        away -= 1
    return 2 * (6 * (home % 6) + away % 6) + serving


def cases(seed):
    table = tuple(bytes(_step(s, e) for s in range(72)) for e in range(8))
    draw = Random(seed).random
    histories = []
    for _ in range(96):
        initial = int(72 * draw())
        serving = initial % 2
        home_chance = 0.42 + 0.16 * draw()
        events = bytearray()
        for drill in range(8):
            if drill:
                serving = int(2 * draw())
                events.append(2 + serving)
            if draw() < 0.08:
                events.append(4 + int(4 * draw()))
            for _ in range(45 + int(16 * draw())):
                chance = home_chance + (0.04 if serving else -0.04)
                serving = 0 if draw() < chance else 1
                events.append(serving)
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Count transfers into rally wins, with separate dial corrections."""
    answers = []
    for initial, events in histories:
        home, away = divmod(initial >> 1, 6)
        play = events.translate(None, b'\x04\x05\x06\x07')
        if len(play) != len(events):
            home += events.count(4) - events.count(5)
            away += events.count(6) - events.count(7)

        # The opening side behaves like the previous rally winner.
        trail = (b'\x01' if initial & 1 else b'\x00') + play
        home += trail.count(b'\x01\x00') + trail.count(b'\x03\x00')
        away += trail.count(b'\x00\x01') + trail.count(b'\x02\x01')
        answers.append(12 * (home % 6) + 2 * (away % 6) + (trail[-1] & 1))
    return tuple(answers)
