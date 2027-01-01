"""Count contiguous storage extents of at least the requested size below a wear limit."""


def solve(data, seed):
    limit = 64 + seed % 129
    minimum = 2 + seed // 129 % 15
    length = 0
    choices = 0
    for x in data:
        if x < limit:
            length += 1
            if length >= minimum:
                choices += length - minimum + 1
        else:
            length = 0
    return choices


def control(data, seed):
    import re
    edge = 63 + seed % 129
    size = 2 + seed // 129 % 15
    pattern = rb"[\x00-\x%02x]{%d,}" % (edge, size)
    count = 0
    for match in re.finditer(pattern, data):
        starts = match.end() - match.start() - size + 1
        count += starts * (starts + 1) // 2
    return count
