"""Closed totals for six rate decisions at the ends of a sample range."""


def _examples(depth, rounds, frames, jobs, stop):
    # A voxel model of side x+1 is archived only at the opening and
    # closing passes. The two roots are distinct for depth >= 2.
    snapshots = (
        "Archive both endpoint cubes",
        "sum((x+1)**3 for x in range(n) if x*(n-1-x) == 0)",
        {"n": depth},
        1 + depth**3,
    )

    # Two large bids differ by x*(rounds-1-x), positive only inside.
    # The interior earns 2² through (rounds-1)² credits. Each tie refunds
    # the fee instead, including the last bid where the two totals are huge.
    fee = 47
    bids = (
        "Refund both tied bids",
        "sum((x+1)**2 if scale*x**2+x < (scale-1)*x**2+n*x "
        "else -fee for x in range(n))",
        {"n": rounds, "scale": 10**15, "fee": fee},
        (rounds-1)*rounds*(2*rounds-1)//6 - 1 - 2*fee,
    )

    # A growing square redraws its new rim until the last frame. The
    # other root is -1. The odd rim sizes telescope to (frames-1)² pixels
    # before the final full redraw of frames² pixels.
    redraw = (
        "Redraw the final square",
        "sum((x+1)**2 if (x+1)*(x+1-n) >= 0 else 2*x+1 for x in range(n))",
        {"n": frames},
        (frames-1)**2 + frames**2,
    )

    # The first scan gets a credit. The difference in the two counts
    # is x², so equality at zero never changes sign. Later scans cost
    # the unit rate for 2 through jobs items.
    credit, unit = 999999, 7
    opening = (
        "Credit the opening scan",
        "sum(-credit if (x+1)**2 <= 2*x+1 else unit*(x+1) for x in range(n))",
        {"n": jobs, "credit": credit, "unit": unit},
        unit*(jobs*(jobs+1)//2 - 1) - credit,
    )

    # The comparison gap is (x-stop)². Drop just the last calibration
    # reading. The remaining signed errors run from -3 to stop-4 pixels.
    # Their cubes sum to the squared triangular number less 27+8+1.
    triangle = (stop-4)*(stop-3)//2
    errors = (
        "Drop the closing calibration reading",
        "sum((x-3)**3 for x in range(n) if x**2-2*stop*x != -(stop**2))",
        {"n": stop+1, "stop": stop},
        triangle**2 - 36,
    )

    # The open interval (0,1) contains no integer check. Both inspections
    # stay on standby, taking hold and hold+1 seconds respectively.
    hold = 23
    inspections = (
        "Adjacent ties leave no active interval",
        "sum((x+2)**3 if x > x**2 else hold+x for x in range(n))",
        {"n": 2, "hold": hold},
        2*hold + 1,
    )
    return snapshots, bids, redraw, opening, errors, inspections


def cases():
    # The final repeated root uses the largest stop with stop² <= 10**15.
    return _examples(10**15, 10**15-1, 10**12+37, 97, 31622776)
