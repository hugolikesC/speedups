"""Total unsigned decimal quantities in a mixed feed and count values clipped by a per-item cap."""


def solve(data, seed):
    cap = 100 + seed % 9900
    number = 0
    reading = 0
    items = 0
    total = 0
    clipped = 0
    for x in data:
        if x >= 48 and x <= 57:
            if reading == 0:
                items += 1
                reading = 1
            if number <= cap:
                number = number * 10 + x - 48
                if number > cap:
                    clipped += 1
        elif reading == 1:
            total += number if number <= cap else cap
            number = 0
            reading = 0
    total += number if number <= cap else cap
    return items, total, clipped


def control(data, seed):
    import re

    cap = 100 + seed % 9900
    count = total = clipped = 0
    for field in re.finditer(rb"[0-9]+", data):
        digits = field[0].lstrip(b"0")
        # A cap below 10,000 never needs an arbitrarily large integer.
        if len(digits) > 4:
            value = cap + 1
        else:
            value = int(digits or b"0")
        count += 1
        if value > cap:
            clipped += 1
            value = cap
        total += value
    return count, total, clipped
