"""Measure pending records and total record-seconds of delay when code 255 flushes a logger."""


def solve(data, seed):
    pending = seed % 64
    delay = 0
    for x in data:
        delay += pending
        if x == 255:
            pending = 0
        else:
            pending += x
    return pending, delay


def control(data, seed):
    # Credit each arriving batch with its time to the next flush or end.
    initial = seed & 63
    seconds = cost = 0
    for count in reversed(data):
        if count == 255:
            seconds = 1
        else:
            cost += seconds * count
            seconds += 1
    end = data.rfind(255)
    pending = initial + sum(data) if end < 0 else sum(memoryview(data)[end + 1:])
    return pending, cost + seconds * initial
