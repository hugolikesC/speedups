"""Sample up to four revisions after the first report. Each score can affect
two feeder fixtures and one court booking. Each move affects one fixture.
True means estimated touches cover less than half the fixture slots, False
means otherwise. Overlapping changes can inflate the estimate.
"""


def group(payload):
    setup, frames = payload
    sample = frames[1:5]
    touches = 0
    for scores, moves in sample:
        touches += 3 * len(scores) + len(moves)
    return 2 * touches < len(sample) * len(setup[2])
