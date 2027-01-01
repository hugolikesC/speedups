"""Score subtitle timing checks against a separately clocked video preview.

Each centisecond x is a possible cue start on a 24 or 30 fps timeline.
The subtitle importer counts frames in binary fixed point and the preview
clock in billionths of a frame. Both round down to the containing frame,
including during negative preroll. Their frame indices are y and z.

The review window runs from the start of subtitle frame y to the nominal
cue time plus a small margin. Its length is measured in fiftieths of a
frame. The importer starts early and advances slightly below nominal speed,
so this length stays positive. The synthetic priority score cubes the length
to give long timing errors more weight. Adjacent frames require checking
both renders with an extra frame of context. The same two checks apply to
wider disagreements, regardless of how many frames lie between the renders.
"""

from random import Random


def _score(step, margin, copies):
    # Expand copies * (margin + step*x - 50*y)**3.
    m, s, f, k = margin, step, 50, copies
    return (k*m**3, 3*k*m*m*s, -3*k*m*m*f,
            3*k*m*s*s, -6*k*m*s*f, 3*k*m*f*f,
            k*s**3, -3*k*s*s*f, 3*k*s*f*f, -k*f**3)


def generate(seed, n):
    rng = Random(seed)
    fps = rng.choice((24, 30))
    step = fps // 2  # fiftieths of a frame per centisecond
    d = 1 << 24
    # An odd increment gives the subtitle phase the full 2**24 period.
    a = (step*d // 50 - 2*rng.randint(2, 18)) | 1
    b = -rng.randint(1, d // 2)

    # Start the preview 350 to 440 thousandths of a frame to either
    # side, then drift in the opposite direction. Both clocks keep
    # advancing and the unrounded positions cross at a positive time.
    side = rng.choice((-1, 1))
    r = 10**9
    p = a*r // d - side*rng.randint(2200, 3500)
    q = b*r // d + side*rng.randint(350, 440)*10**6

    # For the first thousand ticks the gap stays between .34 and .45
    # frame. The lower clock advances .23 to .31 frame per tick. Just
    # before it crosses an integer the higher clock has already crossed.
    # Immediately afterwards their frame indices agree again.
    # At most 57 subframes with the extra context. The largest absolute
    # coefficient is then at most 6 * 57**2 * 50 = 974700.
    margin = rng.randint(1, 7)
    yes = _score(step, margin + 50, 2)
    no = _score(step, margin, 1)
    return n, (a, b, d), "!=", (p, q, r), yes, no


def direct(n, left, rel, right, yes, no):
    """Check each possible subtitle start against the playback clock."""
    assert rel == "!="
    a, b, d = left
    p, q, r = right
    # The y³ term gives the number of renders. Divide the xy² and y²
    # terms by three times that count and the squared subframe scale.
    shared = -no[9] // 50**3
    separate = -yes[9] // 50**3
    step = no[8] // (3 * shared * 50**2)
    margin = no[5] // (3 * shared * 50**2)
    extended = yes[5] // (3 * separate * 50**2)

    score = 0
    for x in range(n):
        subtitle = (a*x + b) // d
        preview = (p*x + q) // r
        lag = step*x - 50*subtitle
        if subtitle != preview:
            score += separate * (lag + extended)**3
        else:
            score += shared * (lag + margin)**3
    return score
