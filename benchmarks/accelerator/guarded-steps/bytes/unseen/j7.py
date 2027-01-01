"""Sum the three color channels of complete RGB pixels and report any trailing bytes."""


def solve(data, seed):
    channel = 0
    r = 0
    g = 0
    red = 0
    green = 0
    blue = 0
    for x in data:
        if channel == 0:
            r = x
            channel = 1
        elif channel == 1:
            g = x
            channel = 2
        else:
            red += r
            green += g
            blue += x
            channel = 0
    return red, green, blue, channel


def control(data, seed):
    tail = len(data) % 3
    end = len(data) - tail
    return sum(data[:end:3]), sum(data[1:end:3]), sum(data[2:end:3]), tail
