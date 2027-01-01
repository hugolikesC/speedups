"""How many bytes does a ticket printer spool for consecutive decimal serials with a line feed after each?"""


def initial(seed):
    serial = 10000 + seed % 90000
    return serial, 5, 100000, 0


def step(serial, width, threshold, size):
    size += width + 1
    serial += 1
    if serial == threshold:
        width += 1
        threshold *= 10
    return serial, width, threshold, size


def control(state, ticks):
    serial, width, threshold, size = state
    end = serial + ticks
    digits = len(str(end))
    limit = 10 ** digits
    # A full-width rectangle overcounts one character in each earlier decade.
    count = (digits + 1) * end - (width + 1) * serial - (limit - threshold) // 9
    return end, digits, limit, size + count
