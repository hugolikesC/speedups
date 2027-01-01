"""Score screen drift as a moving stepping stone fades into view.

The prop starts aligned with a landing guide. The camera pans every frame
but the animator holds the stone between whole position changes. Rounding
down can leave it behind the guide. Sum squared errors in half-pixel
units, weighted by the fade's opacity steps from one through n.
"""

import math
import random


def generate(seed, n):
    rng = random.Random(seed)
    changes_per_second = rng.choice((12, 15, 20, 30))
    pan = rng.randint(1, 5)  # Half pixels per frame.
    # The animation was aligned to a nominal 60 fps camera.
    step = pan * (60 // changes_per_second)  # Half pixels per change.

    # Playback runs at 60000/1001 fps. The cut can start partway
    # through a hold, with b/d of the first change already elapsed.
    d = 60000
    a = changes_per_second * 1001
    b = rng.randrange(d)

    # Expand (x + 1) * (step*y - pan*x)**2.
    xx, xy, yy = pan * pan, -2 * pan * step, step * step
    c = (0, 0, 0, xx, xy, yy, xx, xy, yy, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    pan = math.isqrt(c[3])
    step = math.isqrt(c[5])
    score = 0
    for frame in range(n):
        changes = (a * frame + b) // d
        drift = step * changes - pan * frame
        score += (frame + 1) * drift * drift
    return score
