"""Preview frames for a fictional garden coaster in a tile game.

The train moves x+1 tiles east, turns, then moves y+1 tiles north. Its
finish flag must fit horizontally in six fixed camera views. Each camera
looks at the finish of a reference layout. Its two crop edges bound the
projection of the flag's displacement onto the screen's horizontal axis.

For every layout that passes, the editor renders a top-down locator map
at one pixel per tile for the start and after each move. The job asks
for the total number of map pixels rendered, including the blank margins.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    sx, sy = max(width-1, 0), max(height-1, 0)
    cx = sx*rng.randint(47, 53)//100
    cy = sy*rng.randint(47, 53)//100
    zoom = rng.randint(275, 365)
    rules = []

    # Five views follow tile directions. The last uses the art editor's
    # eight-decimal horizontal axis at 105 degrees, stored as integers.
    # Crop half-widths are in thousandths of the mean adjustable span.
    for u, v in ((4, 1), (1, 1), (-1, 1), (-4, 1), (1, 4),
                 (-25881905, 96592583)):
        radius = (sx+sy)*(zoom + rng.randint(-5, 5))
        # Compare in projection units. Flooring the scaled radius is
        # exact since every projected position is an integer.
        limit = isqrt((u*u + v*v)*radius*radius)//2000
        center = u*cx + v*cy
        rules.append((u, v, center+limit))
        rules.append((-u, -v, limit-center))

    # On square grids each half-width is 27% to 37% of the span.
    # A centered square of half-side 18% fits inside all six bands.
    # The two diagonal views alone confine the result to a diamond
    # of radius at most sqrt(2)*37% in the sum of absolute offsets.
    # Even the closest edge normals differ by over 28 degrees. To see
    # that each edge matters for spans >= 127, walk along its unit
    # normal by (zoom+20)/1000 of the span and round to a grid point.
    # Rounding moves it by <0.71 tile. It still clears that edge, while
    # its projection on any other normal is at most 0.883 times the
    # walk length plus 0.71, inside even the narrowest allowed crop.
    #
    # There are x+2 distinct horizontal positions and y+2 vertical
    # positions. Add the same padding on both sides of the map.
    side = 2 + 2*rng.randint(1, 3)
    linear = side*(side+3)
    # (x+side)*(y+side)*(x+y+3) pixels across all frames.
    c = (3*side*side, linear, linear, side, 2*side+3, side, 0, 1, 1, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    # Each pair lists the right crop edge first, then the left.
    # The first four horizontal axes have unit y coefficient.
    (a_right, a_left, b_right, b_left, c_right, c_left,
     d_right, d_left, e_right, e_left, f_right, f_left) = rules
    pad = c[3]
    total = 0
    for x in range(width):
        # Project the horizontal part once per column. Rounding the
        # lower and upper edges inward gives inclusive limits on y.
        ax, bx = a_right[0]*x, b_right[0]*x
        cx, dx = c_right[0]*x, d_right[0]*x
        ex, fx = e_right[0]*x, f_right[0]*x
        low = max(-a_left[2]-ax, -b_left[2]-bx, -c_left[2]-cx, -d_left[2]-dx,
                  -((e_left[2]+ex)//e_right[1]), -((f_left[2]+fx)//f_right[1]))
        high = min(a_right[2]-ax, b_right[2]-bx, c_right[2]-cx, d_right[2]-dx,
                   (e_right[2]-ex)//e_right[1], (f_right[2]-fx)//f_right[1])
        if low > high or high < 0 or low >= height:
            continue
        pixels_wide = x+pad
        frames = x+3
        for y in range(height):
            if y > high:
                break
            if y >= low:
                total += pixels_wide*(y+pad)*(frames+y)
    return total
