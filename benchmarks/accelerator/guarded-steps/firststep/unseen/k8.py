"""Count inked dots in a packed monochrome bitmap with eight pixels per byte."""


def solve(data, seed):
    ink = 0
    for x in data:
        ones = x - x // 2 - x // 4 - x // 8
        ones -= x // 16 + x // 32 + x // 64 + x // 128
        ink += ones
    return ink


def control(data, seed):
    return int.from_bytes(data, "little").bit_count()
