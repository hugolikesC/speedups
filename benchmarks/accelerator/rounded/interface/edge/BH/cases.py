"""Frame-weighted tracking error for a camera moving in either direction."""


def cases():
    def score(p, slope, first):
        # Positions are in 256ths of a pixel. Compare the two neighboring
        # pixels directly, taking the larger coordinate on an exact tie.
        position, target = p["origin"], p["start"]
        total = 0
        for frame in range(p["n"]):
            pixel, remainder = divmod(position, p["scale"])
            if 2 * remainder >= p["scale"]:
                pixel += 1
            error = pixel * p["scale"] - target
            total += (first + slope * frame) * error * error
            position += p["drive"]
            target += p["speed"]
        return total

    forward = dict(n=11, scale=256, origin=2, drive=63, start=1, speed=61)
    reverse = dict(n=10, scale=256, origin=-32, drive=-96, start=-35, speed=-94)
    pan = dict(n=8, scale=256, origin=4, drive=64, start=6, speed=65)
    error = "(scale*((drive*x+origin+128)//scale)-speed*x-start)"
    shifted = "(scale*((origin-drive+(x+1)*drive+128)//scale)-(start+x*speed))"
    weight = "(2*x+1)"
    end = " for x in range(n))"

    # The two readings in the product have the same affine numerator.
    # Splitting 2*x+1 into (x+1)^2 minus x^2 creates quartic products below.
    repeated = "sum(" + weight + "*" + error + "*" + shifted + end
    quartic = "sum((x+1)**2*" + error + "**2-x**2*" + shifted + "**2" + end
    # The altered slope produces identical pixels on this short shot.
    changed = shifted.replace("(x+1)*drive", "(x+1)*drive+x")
    curved = error.replace("drive*x", "drive*x+x*(x-1)")
    return (
        ("Forward half pixel", "sum(x*" + error + "**2" + end,
         forward, score(forward, 1, 0)),
        ("Negative half pixel", "sum((x+1)*(-" + error + ")**2" + end,
         reverse, score(reverse, 1, 1)),
        ("Regrouped readings", repeated, pan, score(pan, 2, 1)),
        ("Distinct slopes", "sum(" + weight + "*" + error + "*" + changed + end,
         pan.copy(), None),
        ("Quartic intermediates", quartic, pan.copy(), None),
        ("Curved numerator", "sum(x*" + curved + "**2" + end,
         dict(forward, n=2), None),
    )
