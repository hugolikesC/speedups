"""Count samples for an animated brush trail crossing a focus circle.

The brush moves one pixel horizontally per frame. The parameter closest
gives the frame when the brush lines up vertically with the center of the
circle. Its vertical offset stays fixed. Both offset and radius are in
pixels. The preview uses fine sampling when the squared distance is at
most the squared radius and coarse sampling everywhere else.

Each frame adds one mark and redraws the entire trail at the current
sampling rate. Frame x therefore has x+1 marks. The total counts samples
across all rendered frames, including redraws of earlier marks.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Stage the crossing in the first minute at 24 frames per second,
    # or across the whole clip when shorter. Motion continues afterward.
    opening = min(n, 1440)
    closest = opening * rng.randint(45, 55) // 100
    radius = opening * rng.randint(20, 30) // 100
    offset = rng.randint(0, 3 * radius // 4)
    # closest <= 792 and offset <= 324 keep the expanded squared
    # distance's constant term below one million on any length clip.
    params = dict(n=n, closest=closest, offset=offset, radius=radius,
                  fine=rng.choice((4, 8, 16)), coarse=rng.choice((1, 2)))
    source = ("sum(fine * (x + 1) if (x - closest)**2 + offset**2 <= radius**2 "
              "else coarse * (x + 1) for x in range(n))")
    return source, params


def direct(params):
    n = params["n"]
    closest = params["closest"]
    radius = params["radius"]
    offset = params["offset"]
    fine = params["fine"]
    coarse = params["coarse"]
    limit = radius * radius - offset * offset
    total = 0
    for x in range(n):
        dx = x - closest
        rate = fine if dx * dx <= limit else coarse
        total += rate * (x + 1)
    return total
