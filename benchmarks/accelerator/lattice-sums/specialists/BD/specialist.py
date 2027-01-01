"""Sum plotter scores by endpoint residue, with at most 128 residual moves.

The endpoint r relative to its tile lies in [0, width). A seam was crossed
exactly when r < span, including r = 0 on the seam. Its squared distance
from the registration mark is (r - width/2)^2. An odd pitch permutes every
residue of a power-of-two width once per cycle, even for a negative origin.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    pitch, origin, width = left
    end = right[1]
    span = end - origin
    half = width >> 1
    area = width * width
    seam = yes[5] // area
    normal = no[5] // area

    # Round to the nearer whole cycle. A negative remainder removes the
    # last few endpoints, starting one pitch before the first endpoint.
    cycles, count = divmod(n, width)
    if count > half:
        cycles += 1
        count -= width

    score = 0
    if cycles:
        # Six times the squared-distance sum on [-half, half), and on
        # its first span positions, from the sum of consecutive squares.
        all_six = half * (area + 2)
        edge_six = span * (6 * half * (half + 1 - span)
                           + (span - 1) * (2 * span - 1))
        period = (normal * all_six + (seam - normal) * edge_six) // 6
        score = cycles * period
        if not count:
            return score

    mask = width - 1
    if count < 0:
        end -= pitch
        pitch = width - pitch
    r = end & mask
    tail = 0
    for _ in range(abs(count)):
        error = r - half
        tail += error * error * (seam if r < span else normal)
        r = (r + pitch) & mask
    return score - tail if count < 0 else score + tail
