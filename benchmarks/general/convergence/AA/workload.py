"""Basketball scoreboard streak indicators for two- and three-point attempts."""

from random import Random


_LABEL = "Basketball scoreboard streaks for two-point and three-point shots"


def _advance(state, event):
    three, two = divmod(state, 15)
    digit = two if event < 2 else three
    if event & 1:
        digit = min(14, max(digit, 7) + 1)
    else:
        digit = max(0, min(digit, 7) - 1)
    if event < 2:
        return 15 * three + digit
    return 15 * digit + two


def cases(seed):
    draw = Random(seed).random
    table = tuple(bytes(_advance(s, event) for s in range(225))
                  for event in range(4))
    histories = []
    for _ in range(24):
        share_three = 0.18 + 0.32 * draw()
        make_two = 0.45 + 0.16 * draw()
        make_three = 0.28 + 0.15 * draw()
        shots = bytearray()
        for _ in range(36 + int(7 * draw())):
            for _ in range(62 + int(26 * draw())):
                if draw() < share_three:
                    shots.append(3 if draw() < make_three else 2)
                else:
                    shots.append(1 if draw() < make_two else 0)
        histories.append((112, bytes(shots)))
    return {_LABEL: (table, tuple(histories))}


def _indicator(shots, miss, initial):
    """Count outcomes of one kind since its last opposite outcome."""
    made = miss + 1
    last_miss = shots.rfind(miss)
    last_make = shots.rfind(made)
    if last_make > last_miss:
        n = shots.count(made, last_miss + 1)
        if last_miss < 0 and initial > 7:
            n += initial - 7
        return 14 if n >= 7 else 7 + n
    if last_miss > last_make:
        n = shots.count(miss, last_make + 1)
        if last_make < 0 and initial < 7:
            n += 7 - initial
        return 0 if n >= 7 else 7 - n
    return initial


def special(label, table, histories):
    """Use the two independent indicators of this application's fixed table."""
    answers = []
    for initial, shots in histories:
        three, two = divmod(initial, 15)
        answers.append(_indicator(shots, 0, two) + 15 * _indicator(shots, 2, three))
    return tuple(answers)
