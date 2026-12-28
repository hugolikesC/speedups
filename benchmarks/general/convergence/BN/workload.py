"""Recover which parcel carrier faces a reversible sorter's induction scanner."""

from random import Random


_CARRIERS = 48
_PITCH = b"\x00"
_REVERSE = b"\x01"
_HOME = b"\x02"


def _table():
    n = _CARRIERS
    forward = bytes((i + 1) % n for i in range(n))
    backward = bytes(n + (i - 1) % n for i in range(n))
    turn = bytes(range(n, 2 * n)) + bytes(range(n))
    return forward + backward, turn, bytes(2 * n)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    histories = []
    for _ in range(24):
        initial = draw(2 * _CARRIERS)
        log = bytearray()
        for shift in range(2 + draw(2)):
            # A shutdown between shifts requires a new reference cycle.
            if shift and draw(3) != 0:
                log.extend(_HOME)
            for _ in range(10 + draw(6)):
                log.extend(_PITCH * (75 + draw(41)))
                if draw(4) == 0:
                    # Jog back a few positions for a missed scan, then resume.
                    log.extend(_REVERSE)
                    log.extend(_PITCH * (1 + draw(5)))
                    log.extend(_REVERSE)
        histories.append((initial, bytes(log)))
    return {"Track parcel carriers at a reversible warehouse sorter":
            (_table(), tuple(histories))}


def special(label, table, histories):
    """Recover position and direction from signed runs of encoder pulses."""
    n = len(table[0]) // 2
    home = table[_HOME[0]][0]
    answers = []
    for state, log in histories:
        last = log.rfind(_HOME)
        if last >= 0:
            state = home
            log = log[last + 1:]
        reverse, carrier = divmod(state, n)
        runs = log.split(_REVERSE)
        turns = len(runs) - 1
        # Odd-numbered runs travel against the starting direction.
        opposing = sum(map(len, runs[1::2]))
        distance = len(log) - turns - 2 * opposing
        carrier = (carrier - distance if reverse else carrier + distance) % n
        answers.append(carrier + n * (reverse ^ (turns & 1)))
    return tuple(answers)
