"""Measure finger travel, presses and stationary presses for digits typed on a telephone keypad."""


def solve(data, seed):
    col = (seed - 1) % 3
    row = (seed - 1) // 3 % 3
    distance = 0
    presses = 0
    stationary = 0
    for x in data:
        if x >= 48 and x <= 57:
            presses += 1
            if x == 48:
                next_col = 1
                next_row = 3
            else:
                next_col = (x - 49) % 3
                next_row = (x - 49) // 3
            if next_col == col and next_row == row:
                stationary += 1
            distance += next_col - col if next_col > col else col - next_col
            distance += next_row - row if next_row > row else row - next_row
            col = next_col
            row = next_row
    return distance, presses, stationary


def control(data, seed):
    digits = data.translate(None, bytes(range(48)) + bytes(range(58, 256)))
    keys = ((1, 3), (0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2))
    a, b = keys[1 + (seed - 1) % 9]
    moved = still = 0
    for code in digits:
        x, y = keys[code - 48]
        travel = abs(a - x) + abs(b - y)
        if not travel:
            still += 1
        moved += travel
        a, b = x, y
    return moved, len(digits), still
