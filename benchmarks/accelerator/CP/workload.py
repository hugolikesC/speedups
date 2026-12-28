"""Preview the next bookable pickup slot after each rental car returns."""

from random import Random


# Minutes by cleaning grade, with standard and large vehicles in each row.
_CLEAN = ((0, 0), (10, 14), (22, 32), (50, 65))


def label():
    return "Rental car turnaround slots"


def _duration(order):
    large = (order >> 2) & 1
    intake = 6 + 3 * large
    cleaning = _CLEAN[order & 3][large]
    level = (order >> 4) & 7

    if order & 8:
        if level >= 6:
            return intake + cleaning
        charge = 4 + (6 - level) * (7 + 2 * large)
        if order & 128:
            # A powered bay lets charging overlap the cleaning appointment.
            return intake + max(charge, cleaning)
        return intake + cleaning + 14 + charge

    if level < 7:
        return intake + cleaning + 5 + (7 - level) * (1 + large)
    return intake + cleaning


def score(item):
    minute, order = divmod(item, 256)
    return minute + _duration(order)


def post(value):
    return (value + 14) // 15


def special(payload):
    _, frames = payload
    # The low byte is a fraction of a minute in these scaled units. It
    # cannot change which side of a whole quarter-hour boundary we reach.
    bias = tuple(256 * (_duration(order) + 14) for order in range(256))
    result = []
    for _, items in frames:
        result.append(tuple((x + bias[x & 255]) // (256 * 15) for x in items))
    return tuple(result)


def _order(pick):
    clean = (0, 1, 1, 1, 1, 2, 2, 3)[pick(8)]
    large = 4 if pick(4) == 0 else 0
    electric = 8 if pick(3) == 0 else 0
    bay = 128 if electric and pick(2) else 0
    return clean | large | electric | (pick(8) << 4) | bay


def _reservation(pick):
    minute = 360 + 15 * pick(57)
    return 256 * minute + _order(pick)


def _revise(item, pick):
    minute, order = divmod(item, 256)
    edit = pick(6)
    if edit < 2:
        minute += (-10, -5, 5, 10, 15, 20)[pick(6)]
    elif edit == 2:
        order = (order & ~3) | pick(4)
    elif edit == 3:
        order = (order & ~112) | (pick(8) << 4)
    elif edit == 4 and order & 8:
        order ^= 128
    else:
        # A different vehicle is now due back on this reservation.
        order = _order(pick)
    return 256 * minute + order


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    board = [_reservation(pick) for _ in range(156 + pick(31))]
    ordinary = [((), tuple(board))]
    for _ in range(31):
        for _ in range(5 + pick(10)):
            i = pick(len(board))
            board[i] = _revise(board[i], pick)
        for _ in range(pick(3)):
            board.pop(pick(len(board)))
        for _ in range(pick(3)):
            board.append(_reservation(pick))
        ordinary.append(((), tuple(board)))

    # A regional view receives a fresh branch-day manifest at each step.
    adverse = []
    for _ in range(32):
        opening = 240 + pick(121)
        arrivals = tuple(256 * (opening + pick(1000)) + _order(pick)
                         for _ in range(112 + pick(129)))
        adverse.append(((), arrivals))

    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}
