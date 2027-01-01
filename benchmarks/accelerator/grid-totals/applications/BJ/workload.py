"""Count cell paints for marker previews on a stylized fairground map.

Columns increase to the right and rows downwards from the entrance at
(0, 0). The entrance, ride queue, stage and food court each have a
triangular corner label. A marker can start on a cell whose center lies
outside all four label interiors. Centers on the sloping edges qualify.
These restrictions apply only to the start of the preview.

For each eligible start the editor holds the marker still, then moves
it left and up to the entrance. Horizontal and vertical steps can take
different numbers of frames. Every frame repaints the same rectangular
crop from the entrance to the start, including both endpoints. The sum
over all previews counts cells painted. The cubic terms arise because
both crop area and animation length grow with the starting coordinates.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)

    def corner():
        # Lay out each leg at 36 to 48 percent of its map dimension,
        # rounding up to whole cells. Retain positive lengths on empty maps.
        run = max(1, (rng.randint(360, 480)*width + 999)//1000)
        rise = max(1, (rng.randint(360, 480)*height + 999)//1000)
        # For local distances i,j in cells from this corner, require
        # rise*(i+1/2) + run*(j+1/2) >= run*rise. The left side without
        # the half-cell shifts is integral, so round the threshold up.
        return rise, run, run*rise - (run+rise)//2

    last_x, last_y = max(0, width-1), max(0, height-1)
    u, v, t = corner()
    entrance = (-u, -v, -t)
    u, v, t = corner()
    queue = (u, -v, u*last_x-t)
    u, v, t = corner()
    stage = (-u, v, v*last_y-t)
    u, v, t = corner()
    food = (u, v, u*last_x+v*last_y-t)

    hold = rng.randint(2, 12)
    across = rng.randint(1, 4)
    up = rng.randint(1, 4)
    # (x+1)*(y+1)*(hold + across*x + up*y)
    c = (hold, hold+across, hold+up, across, hold+across+up, up,
         0, across, up, 0)
    return width, height, (entrance, queue, stage, food), c


def direct(width, height, rules, c):
    """Scan the grid, rounding the two top edges up and bottom edges down."""
    if not width or not height:
        return 0
    (ex, ey, e), (qx, qy, q), (sx, sy, s), (fx, fy, f) = rules
    hold, across, up = c[0], c[7], c[8]
    total = 0
    for x in range(width):
        first = max(-((e-ex*x)//(-ey)), -((q-qx*x)//(-qy)))
        last = min((s-sx*x)//sy, (f-fx*x)//fy)
        if last < first:
            continue
        frames = hold + across*x
        column = 0
        for y in range(height):
            if first <= y <= last:
                column += (y+1)*(frames + up*y)
        total += (x+1)*column
    return total
