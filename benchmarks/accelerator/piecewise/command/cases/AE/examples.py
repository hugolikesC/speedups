"""Book production totals for two runs with zero-based positions."""


def cases():
    # One book block per second waits for one of two shipments.
    # The split is at 99999.5 seconds. The two adjacent samples go
    # straight to inspection. Count page-seconds of queued inventory.
    wait = ("if", "<", 0, 2, -199999, ("-", 100000, "x"), ("-", 200000, "x"))
    # Blocks 20000 through 139999 include a 32-page supplement.
    pages = ("if", "<", 4, -2*(39999 + 279999), 39999*279999, 352, 320)
    queue = ("if", "==", 1, -199999, 99999*100000, 0, ("*", pages, wait))

    # Estimate ink and primer in femtolitres across a run of raster sites.
    # The illustrated middle half uses three drops per site. A change
    # of paper at the midpoint changes the volume of each drop.
    n = 10**15
    left, right = n//2 - 1, 3*n//2 - 1
    drops = ("if", "<", 4, -2*(left + right), left*right, 3, 1)
    volume = ("if", ">", 0, 2, 1 - n, 2200, 1800)
    # Include both primer edges. The squared distance threshold is
    # one above a perfect square, putting the roots just past the edges.
    mid, radius = n//2, 10**10
    primer = ("if", "<", 1, -2*mid, mid*mid - radius*radius - 1, 600, 0)
    fluids = ("+", ("*", drops, volume), primer)
    return (("holding", 200000, queue), ("fluids", n, fluids))
