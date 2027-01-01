"""Sum the camera's quantization errors using the nearest full period.

Write r = (a*x+b) mod d and let cut = d - gap. The covered marker
gives error d/2 - r. At r >= cut the upper marker is one row higher,
so its error after subtracting the gap is d/2 - (r-cut). The coefficient
tuples are fixed expansions of those squared errors.

Every generated drop is coprime to its row spacing. A period visits all
d residues once, giving two runs of squared errors (d/2 - j)^2 with
j starting at zero, of lengths cut and gap. Summing those progressions
and using cut + gap = d gives d*(d*d+2)/12 + cut*gap. Only an incomplete
period depends on the initial phase. Its shorter side has at most 50
frames, regardless of the length of the requested descent.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    a, b, d = left
    gap = right[1] - b
    cut = d - gap
    half = d // 2

    # Skip the period calculation on short traces. For a longer one,
    # a signed remainder chooses between adding a prefix and removing
    # the suffix just before the next period begins.
    score = 0
    if n > half:
        periods, rem = divmod(n + half, d)
        score = periods * (d * (d*d + 2) // 12 + cut * gap)
        n = rem - half
        if not n:
            return score

    upper = half + cut
    if n == 1:
        r = b % d
        error = (half if r < cut else upper) - r
        return score + error * error

    # Negative frame numbers have the same residues as their positions
    # at the end of a full period. Walk backward from frame -1 in that case.
    if n < 0:
        heights = range(b-a, b+a*(n-1), -a)
    else:
        heights = range(b, b+a*n, a)
    partial = 0
    for height in heights:
        r = height % d
        error = (half if r < cut else upper) - r
        partial += error * error
    return score - partial if n < 0 else score + partial
