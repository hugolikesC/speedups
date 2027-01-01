"""Which output positions hold two test channels after successive rectangular interleaver stages?"""


def initial(seed):
    width = 3 + seed % 26
    height = 4 + seed // 29 % 28
    slots = width * height
    first = seed % slots
    second = (first + slots // 2) % slots
    return width, height, first, second


def step(width, height, first, second):
    first = first % width * height + first // width
    second = second % width * height + second // width
    return width, height, first, second


def control(state, ticks):
    width, height, first, second = state
    # A transpose multiplies each interior index by height modulo the last index.
    last = width * height - 1
    factor = pow(height, ticks, last)
    a = last if first == last else first * factor % last
    b = last if second == last else second * factor % last
    return width, height, a, b
