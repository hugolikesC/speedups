"""Total squared duration error across all clips in the cue index."""


def solve(bounds, expr):
    marks = bounds[0][0]
    if marks < 2:
        return 0
    drift = expr[1][1]
    square = marks * marks
    return (square * (square - 1) // 12) * (drift * drift)
