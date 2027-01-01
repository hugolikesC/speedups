"""Extra texture writes when a growing square changes size between renderers.

An animation expands a square by speed pixels per second. Its starting
side length is side + phase/fps pixels. Export uses the whole pixels of
the exact position at each frame. Preview instead advances by a fixed
increment with 48 fractional bits and snaps to the nearest pixel, ties up.

If the two integer sides agree, export can reuse the preview texture.
Otherwise it writes a fresh square with a filter border on all four sides.
The extra bytes are the padded area times the bytes per pixel.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    fps = rng.choice((30, 60))
    # Both speeds move close to half a pixel per frame. Their fixed-point
    # increments differ from the exact rates by just 1/(15*unit) pixels
    # per frame. Matches and mismatches recur throughout long sequences.
    speed = rng.choice((13, 17)) * (fps // 30)
    phase = rng.randrange(fps)
    unit = 1 << 48
    # Quantize the start and per-frame advance independently. Adding
    # half a pixel to the start makes the final integer division round.
    step = (speed * unit + fps//2) // fps
    bias = (phase * unit + fps//2) // fps + unit//2
    params = dict(n=n, fps=fps, speed=speed, phase=phase,
                  step=step, bias=bias, unit=unit, side=rng.randint(32, 192),
                  border=rng.randint(1, 4), pixelbytes=rng.choice((4, 8, 16)))
    source = ("sum(pixelbytes * ((side + 2*border) + ((speed*x + phase)//fps))**2 "
              "for x in range(n) if (speed*x + phase)//fps != (step*x + bias)//unit)")
    return source, params


def direct(params):
    n = params["n"]
    speed, phase, fps = params["speed"], params["phase"], params["fps"]
    step, bias, unit = params["step"], params["bias"], params["unit"]
    padded = params["side"] + 2 * params["border"]
    pixelbytes = params["pixelbytes"]
    total = 0
    for x in range(n):
        export = (speed*x + phase)//fps
        preview = (step*x + bias)//unit
        if export != preview:
            edge = padded + export
            total += pixelbytes * edge * edge
    return total
