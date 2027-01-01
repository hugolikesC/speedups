"""Report unpaired opening and closing parentheses and peak nesting in a typesetting feed."""


def solve(data, seed):
    depth = 0
    extra = 0
    peak = 0
    for x in data:
        if x == 40:
            depth += 1
            if depth > peak:
                peak = depth
        elif x == 41:
            if depth == 0:
                extra += 1
            else:
                depth -= 1
    return depth, extra, peak


def control(data, seed):
    discard = bytes(range(40)) + bytes(range(42, 256))
    marks = data.translate(None, discard)
    # A new low in the raw balance identifies an unmatched closing mark.
    balance = floor = highest = 0
    for mark in marks:
        if mark == 40:
            balance += 1
            if balance - floor > highest:
                highest = balance - floor
        else:
            balance -= 1
            if balance < floor:
                floor = balance
    return balance - floor, -floor, highest
