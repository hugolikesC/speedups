"""Uncompressed storage for comparing adjacent timelapse segments."""

from random import Random


def generate(seed, n):
    bits = Random(seed).getrandbits
    frames = (3, 4, 6, 8, 10, 12, 15, 24)[bits(3)]
    timestamp = (4, 8)[bits(1)]
    score = (2, 4)[bits(1)]
    header = (32, 48, 64, 96)[bits(2)]

    # Number the possible edit boundaries from zero. Two adjacent clips
    # are determined by a strict ordering of three distinct boundaries.
    bounds = ((n,), (0, 1), (0, 0, 1))
    end, cut, start = ("var", 0), ("var", 1), ("var", 2)
    left = ("*", frames, ("-", cut, start))
    right = ("*", frames, ("-", end, cut))
    stamps = ("*", timestamp, ("+", left, right))
    grid = ("*", score, ("*", left, right))
    return bounds, ("+", header, ("+", stamps, grid))


def direct(bounds, expr):
    """Visit each pair and add its header, timestamps and comparison grid."""
    _, header, (_, stamps, grid) = expr
    _, timestamp, (_, left, right) = stamps
    left_stride, right_stride = left[1], right[1]
    score = grid[1]
    total = 0
    for end in range(bounds[0][0]):
        for cut in range(end):
            right_frames = (end - cut) * right_stride
            fixed = header + timestamp * right_frames
            # Each block on the left adds its stamps and one grid row per frame.
            block = left_stride * (timestamp + score * right_frames)
            earliest = fixed + cut * block
            for start in range(cut):
                total += earliest - start * block
    return total
