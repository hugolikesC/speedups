"""Which contiguous interval of trading hours yields the highest profit after a stall's hourly costs?"""


def solve(seed, n):
    stream = seed
    running = 0
    begin = 0
    best = 0
    first = 0
    end = 0
    for i in range(n):
        stream = (214013 * stream + 2531011) % 2147483648
        gain = stream // 256 % 91 - 46
        running += gain
        if running < 0:
            running = 0
            begin = i + 1
        elif running > best:
            best = running
            first = begin
            end = i + 1
    return first, end, best


def control(seed, n):
    stream = seed
    total = lowest = low_index = 0
    start = stop = best = 0
    for hour in range(1, n + 1):
        stream = (214013 * stream + 2531011) % 2147483648
        total += stream // 256 % 91 - 46
        if total < lowest:
            lowest = total
            low_index = hour
        elif total - lowest > best:
            best = total - lowest
            start = low_index
            stop = hour
    return start, stop, best
