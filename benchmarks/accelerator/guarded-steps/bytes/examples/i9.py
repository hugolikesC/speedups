"""How many decimal runs in a measurement log exceed a selected limit even when runs have leading zeros?"""


def solve(data, seed):
    limit = 1 + seed % 1000000
    active = 0
    value = 0
    numbers = 0
    over = 0
    for x in data:
        if x >= 48 and x <= 57:
            if active == 0:
                numbers += 1
                active = 1
            if value <= limit:
                value = 10 * value + x - 48
                if value > limit:
                    over += 1
        else:
            active = 0
            value = 0
    return numbers, over


def control(data, seed):
    import re
    threshold = str(1 + seed % 1000000).encode("ascii")
    width = len(threshold)
    count = over = 0
    for run in re.finditer(rb"[0-9]+", data):
        count += 1
        digits = run[0].lstrip(b"0")
        if len(digits) > width or (len(digits) == width and digits > threshold):
            over += 1
    return count, over
