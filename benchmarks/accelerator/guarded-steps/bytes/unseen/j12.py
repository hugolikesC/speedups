"""Inspect a stream of one-byte length-prefixed records and quantify any truncated final payload."""


def solve(data, seed):
    remaining = 0
    size = 0
    count = 0
    payload = 0
    largest = 0
    for x in data:
        if remaining == 0:
            size = x
            remaining = x
        else:
            remaining -= 1
        if remaining == 0:
            count += 1
            payload += size
            if size > largest:
                largest = size
    return count, payload, largest, remaining


def control(data, seed):
    count = pos = biggest = 0
    length = len(data)
    while pos < length:
        size = data[pos]
        end = pos + 1 + size
        if end > length:
            return count, pos - count, biggest, end - length
        pos = end
        count += 1
        if size > biggest:
            biggest = size
    return count, pos - count, biggest, 0
