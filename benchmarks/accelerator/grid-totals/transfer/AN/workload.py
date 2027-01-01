"""Spread of a virtual spotlight over a library of animated cues.

A preview starts at the parking mark (-1, 0), moves right to abscissa x,
then up to ordinate y. Each step ends with a short pause. The animator
adds a final hold and wants the sum of squared distances from the park
mark across the frames of every possible cue. Only the landing mark has
to lie inside the stage graphic. Positions are in grid cells. The score
is six times the total in cell²·frames, which keeps the coefficients
integral when summing the squares of the step numbers.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    w, h = max(0, width-1), max(0, height-1)
    x0 = w*rng.randint(6, 12)//100
    x1 = w-w*rng.randint(6, 12)//100
    y0 = h*rng.randint(6, 12)//100
    y1 = h-h*rng.randint(6, 12)//100
    # The inset leaves about 76 to 88 percent of each side. The central
    # strip from x0+radius through x1-radius spans at least a fifth of
    # that width and retains the entire inset height, even on long grids.
    radius = min(x1-x0, y1-y0)*rng.randint(28, 40)//100
    rules = [(-1, 0, -x0), (1, 0, x1), (0, -1, -y0), (0, 1, y1)]

    # Three tangent facets at each rounded corner. Pythagorean triples
    # give exact unit normals after division by the hypotenuse. The
    # middle bevel varies near 45 degrees. The odd n is coprime to m,
    # so its slope keeps the full denominator 2*m*n above three million.
    m = 2000
    n = 10*rng.randint(77, 88) + rng.choice((1, 3, 7, 9))
    middle = m*m-n*n, 2*m*n, m*m+n*n
    for a, b, length in ((12, 5, 13), middle, (5, 12, 13)):
        # Inward clearances dx,dy from either corner must satisfy
        # a*dx + b*dy >= (a+b-length)*radius.
        cut = (a+b-length)*radius
        rules.extend(((a, b, a*x1+b*y1-cut), (-a, b, -a*x0+b*y1-cut),
                      (a, -b, a*x1-b*y0-cut), (-a, -b, -a*x0-b*y0-cut)))

    pan = rng.randint(1, 5)
    rise = rng.randint(1, 4)
    hold = rng.randint(8, 36)
    # The rightward steps contribute pan times the sum of squares
    # from 1 through x+1, before multiplying the score by six.
    # Each upward step j contributes rise*((x+1)^2+j^2). The final
    # position contributes hold*((x+1)^2+y^2) on top of its step.
    c = (6*(pan+hold), 13*pan+12*hold, 7*rise, 9*pan+6*hold,
         12*rise, 3*rise+6*hold, 2*pan, 6*rise, 0, 2*rise)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Clip each column with the three bevel angles and visit its marks."""
    if not width or not height:
        return 0
    x0, x1 = -rules[0][2], rules[1][2]
    y0, y1 = -rules[2][2], rules[3][2]
    a, b, line1 = rules[4]
    u, v, line2 = rules[8]
    g, h, line3 = rules[12]
    cut1 = a*x1+b*y1-line1
    cut2 = u*x1+v*y1-line2
    cut3 = g*x1+h*y1-line3
    radius = cut1//4  # 12 + 5 - 13
    start, cx, cy, cxx, cxy, cyy, cxxx, cxxy, _, cyyy = c
    total = 0
    for x in range(width):
        if x < x0 or x > x1:
            continue
        # For each angle the nearer vertical wall gives the stricter
        # bound. Top and bottom lose the same number of rows.
        dx = min(x-x0, x1-x)
        trim = 0
        if dx < radius:
            trim = max(0, (cut1-a*dx+b-1)//b, (cut2-u*dx+v-1)//v,
                       (cut3-g*dx+h-1)//h)
        low, high = y0+trim, y1-trim
        fixed = start+x*(cx+x*(cxx+cxxx*x))
        linear = cy+x*(cxy+cxxy*x)
        for y in range(height):
            if y < low:
                continue
            if y > high:
                break
            total += fixed+y*(linear+y*(cyy+cyyy*y))
    return total
