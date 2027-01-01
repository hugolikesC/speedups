"""Score frame label discrepancies during a simulated tape transfer.

The nominal rate is 25 frames per second with k polls per frame. The tape
counter starts exactly at the beginning of frame -preroll. The timeline
marker starts a few polls ahead or behind. Both advance at slightly
different rates. A position is in millionths of a nominal poll. Dividing
by k million and rounding down gives the current frame label, including
negative labels before the start of the program.

Each poll costs a routine check. Disagreement flags all tape frames since
the transfer began, including the current frame, for review. The synthetic
priority per flagged frame is a base weight times one plus the squared
offset in polls from the current tape frame's nominal start. This rates a
disagreement far from that start more heavily and counts repeated flags.
The result is a sum of review points, with no tape length or counter wrap.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    k = rng.choice((8, 10, 12, 16))
    preroll = rng.randint(1, 6)
    side = rng.choice((-1, 1))
    lead = rng.randint(3, 5)
    tape_trim = rng.choice((17, 19, 21, 23, 27, 29, 31))
    marker_trim = rng.choice((3, 7, 9, 11))

    # The slower clock starts ahead. They cross after lead million
    # polls divided by the sum of the two trims in parts per million.
    unit = 1_000_000
    frame = unit * k
    start = -preroll * frame
    left = (unit + side * tape_trim, start, frame)
    right = (unit - side * marker_trim, start + side * lead * unit, frame)

    # Both slopes are coprime to a million and odd. Since k is even,
    # each reduced period is at least two million polls. At polls 1..999
    # each accumulated trim has magnitude strictly between zero and one
    # poll. The two effective integer poll offsets are 0 and lead-1,
    # or -1 and -lead. Each block of k polls has lead-1 discrepancies.
    routine = rng.randint(1, 4)
    weight = rng.randint(1, 5)
    count = preroll + 1
    shift = preroll * k
    # Review cost is weight * (y + count) * (1 + (x - shift - k*y)**2).
    yes = (routine + weight * count * (1 + shift * shift),
           -2 * weight * count * shift,
           weight * (1 + shift * shift + 2 * k * count * shift),
           weight * count,
           -2 * weight * (shift + k * count),
           weight * k * (k * count + 2 * shift),
           0, weight, -2 * weight * k, weight * k * k)
    no = (routine, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return n, left, "!=", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Read both counters at each poll and score each flagged frame set."""
    tape_step, tape_pos, frame = left
    marker_step, marker_pos, marker_frame = right
    first_label = tape_pos // frame
    polls_per_frame = frame // 1_000_000
    weight = yes[7]
    points = no[0] * n
    for poll in range(n):
        label = tape_pos // frame
        if label != marker_pos // marker_frame:
            elapsed = label - first_label
            offset = poll - elapsed * polls_per_frame
            points += weight * (elapsed + 1) * (1 + offset * offset)
        tape_pos += tape_step
        marker_pos += marker_step
    return points
