"""Total rehearsal penalties for feasible pairs of stage projection cues.

A projection builds from beat zero to a peak at beat x and fades over
another x beats. A second projection enters at beat y and stays through
the fade. The grid bounds the two cue times, so the fade may end later.
Both the gap y-x and the overlap 2*x-y must fit the director's limits.

On beat k after the peak, waiting for the second cue costs 6*rate*k²
points. A gap of g beats includes k from 1 through g, so the accumulated
penalty is rate*g*(g+1)*(2*g+1). Each beat showing both layers also costs
a fixed number of points. The score sums these costs over all valid pairs.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    span = min(width, height)
    # Scale both timing windows to the shorter cue track, in whole beats.
    min_gap = max(1, span * rng.randint(1, 4) // 64)
    max_gap = max(min_gap, span * rng.randint(23, 28) // 64)
    min_overlap = max(1, span * rng.randint(1, 4) // 64)
    max_overlap = max(min_overlap, span * rng.randint(32, 43) // 64)
    rules = ((1, -1, -min_gap), (-1, 1, max_gap),
             (-2, 1, -min_overlap), (2, -1, max_overlap))

    rate = rng.randint(1, 5)
    layer = rng.randint(3, 12)
    # Expand rate*(2*g³ + 3*g² + g) + layer*(2*x-y) in x and y.
    c = (0, 2*layer-rate, rate-layer, 3*rate, -6*rate, 3*rate,
         -2*rate, 6*rate, -6*rate, 2*rate)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Scan possible entrance beats in order for each peak."""
    if not width or not height:
        return 0
    min_gap, max_gap = -rules[0][2], rules[1][2]
    min_overlap, max_overlap = -rules[2][2], rules[3][2]
    rate = c[9] // 2
    layer = rate - c[2]
    score = 0
    for x in range(width):
        fade_end = x + x
        first = max(x + min_gap, fade_end - max_overlap)
        if first >= height:
            break
        last = min(x + max_gap, fade_end - min_overlap)
        if first > last:
            continue
        for y in range(height):
            if y < first:
                continue
            if y > last:
                break
            gap = y - x
            score += rate*gap*(gap+1)*(2*gap+1) + layer*(fade_end-y)
    return score
