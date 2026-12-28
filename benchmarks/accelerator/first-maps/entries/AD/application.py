"""Home goal difference for completed fixtures on a fixed-width results feed."""

from operator import sub


def label():
    return "Home goal difference from fixture board rows"


def unique(seed, n):
    draw, east_start = divmod(seed - 1, 10000)
    score_shift, west_start = divmod(draw, 10000)
    rows = []
    for i in range(n):
        east = (east_start + 137 * i) % 10000
        west = (west_start + 673 * i) % 10000
        score = (score_shift + east + west // 100) % 25
        home, away = divmod(score, 5)
        rows.append(b"E%04d-W%04d %d-%d" % (east, west, home, away))
    return tuple(rows)


def convert(item):
    # The two ASCII digit offsets cancel in the difference.
    return item[-3] - item[-1]


def fast(items):
    n = len(items)
    if n < 8:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n
    board = b"".join(items)
    return tuple(map(sub, board[12::15], board[14::15]))
