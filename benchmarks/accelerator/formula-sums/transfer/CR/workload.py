"""Score palette previews for a 128 by 128 pixel winter scene.

The frame editor offers n warm settings and h cool settings, both from
zero. Each warm step adds (2, 1, 1) to red, green and blue, and each cool
step adds (1, 1, 2). Each channel needs enough headroom even at its
brightest opaque pixel. The artist wants a minimum green lift and limits
the extra red relative to blue to keep the scene cool.

Every opaque pixel changes by the same three amounts. The editor scores
a preview by summing cubed channel changes over those pixels, with extra
weight on green. This emphasizes large shifts. The result is the total
score in weighted cubed color units across all acceptable previews.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # The longer slider spans the full channel scale. The green channel
    # already has a brighter highlight, leaving less room to increase it.
    scale = max(0, n - 1, h - 1)
    params = dict(
        n=n, h=h,
        redroom=scale - scale // rng.randint(13, 21),
        greenroom=scale // 2 + scale // rng.randint(12, 18),
        blueroom=scale - scale // rng.randint(13, 21),
        lift=scale // rng.randint(6, 10),
        cast=scale // 3 + scale // rng.randint(14, 20),
        pixels=rng.randint(2048, 16384),
        emphasis=rng.randint(2, 4),
    )
    source = ("sum(pixels * ((2 * x + y)**3 + emphasis * (x + y)**3 + (x + 2 * y)**3) "
              "for x in range(n) for y in range(h) "
              "if (2 * x + y <= redroom) and (x + y <= greenroom) "
              "and (x + 2 * y <= blueroom) and (x + y >= lift) and (x - y <= cast))")
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    redroom, greenroom, blueroom = params["redroom"], params["greenroom"], params["blueroom"]
    lift, cast = params["lift"], params["cast"]
    pixels, emphasis = params["pixels"], params["emphasis"]
    if not h:
        return 0
    total = 0
    for x in range(n):
        if 2 * x > redroom:
            break
        for y in range(h):
            green = x + y
            red = green + x
            blue = green + y
            # All three increases are monotone in the cool setting.
            if red > redroom or green > greenroom or blue > blueroom:
                break
            if green >= lift and x - y <= cast:
                total += pixels * (red**3 + emphasis * green**3 + blue**3)
    return total
