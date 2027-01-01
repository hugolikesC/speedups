"""Report overexposed samples, highlight runs and the longest run on a scanner strip."""


def solve(data, seed):
    limit = 224 + seed % 32
    count = 0
    groups = 0
    current = 0
    longest = 0
    for x in data:
        if x >= limit:
            count += 1
            if current == 0:
                groups += 1
            current += 1
            if current > longest:
                longest = current
        else:
            current = 0
    return count, groups, longest


def control(data, seed):
    import re

    threshold = 224 + seed % 32
    pattern = b"[" + bytes([threshold]) + b"-\xff]+"
    samples = runs = best = 0
    for span in re.finditer(pattern, data):
        size = span.end() - span.start()
        runs += 1
        samples += size
        if size > best:
            best = size
    return samples, runs, best
