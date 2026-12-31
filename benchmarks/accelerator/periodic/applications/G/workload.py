"""A motion control dolly orbiting a product on a moving conveyor."""

from random import Random


def _cue(half_frames, dvx, dvy):
    # Linear velocity ramp. The displacement is the mean endpoint
    # velocity times the duration, which is always an even frame count.
    frames = 2 * half_frames
    return (
        (1, 0, frames, 0, half_frames * dvx),
        (0, 1, 0, frames, half_frames * dvy),
        (0, 0, 1, 0, dvx),
        (0, 0, 0, 1, dvy),
    )


def generate(seed, ticks):
    """Return the initial state, four motion cues and requested cue count."""
    rng = Random(seed)
    x = rng.randint(-400_000, 400_000)
    y = rng.randint(-400_000, 400_000)
    belt = rng.randint(300, 1500)

    # The four velocity marks relative to the belt are u, v, -u and -v.
    ux, uy = rng.randint(3000, 7000), rng.randint(-1200, 1200)
    vx, vy = rng.randint(-1200, 1200), rng.randint(3000, 7000)
    if rng.getrandbits(1):
        vy = -vy
    h, k = rng.randint(10, 30), rng.randint(10, 30)
    state = (x, y, belt + ux, uy)
    schedule = (
        _cue(h, vx - ux, vy - uy),
        _cue(k, -ux - vx, -uy - vy),
        _cue(h, ux - vx, uy - vy),
        _cue(k, ux + vx, uy + vy),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Execute each cue in order, using micrometres and frames."""
    if ticks == 0:
        return state
    x, y, vx, vy = state
    remaining = ticks
    if ticks > len(schedule):
        laps, remaining = divmod(ticks, len(schedule))
        cues = tuple((a[2], a[4], b[4], c[4], d[4]) for a, b, c, d in schedule)
        for _ in range(laps):
            for frames, dx, dy, dvx, dvy in cues:
                x += frames * vx + dx
                y += frames * vy + dy
                vx += dvx
                vy += dvy
    for a, b, c, d in schedule[:remaining]:
        x += a[2] * vx + a[4]
        y += b[3] * vy + b[4]
        vx += c[4]
        vy += d[4]
    return x, y, vx, vy
