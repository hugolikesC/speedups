"""Move a pixel-art moth and accumulate the positions of its trail samples."""

from random import Random


def _step(ax, ay):
    # Substitute the new velocity into position and the new position into
    # each running sum so that every row reads the same old state.
    return (
        (1, 0, 1, 0, 0, 0, ax),
        (0, 1, 0, 1, 0, 0, ay),
        (0, 0, 1, 0, 0, 0, ax),
        (0, 0, 0, 1, 0, 0, ay),
        (1, 0, 1, 0, 1, 0, ax),
        (0, 1, 0, 1, 0, 1, ay),
    )


def generate(seed, ticks):
    """Choose the flight path independently of the requested playback length."""
    bits = Random(seed).getrandbits
    x = 16 * (32 + bits(8))
    y = 16 * (48 + bits(7))
    direction = 1 if bits(1) else -1
    cruise = direction * (16 + bits(4))
    a = direction * (1 + bits(2))
    b = 3 + bits(3)
    phase = bits(3)

    # Eight velocity offsets around an ellipse, in sixteenths of a pixel
    # per frame. Opposite offsets cancel over a complete wingbeat.
    poses = (
        (3 * a, 0), (2 * a, 2 * b), (0, 3 * b), (-2 * a, 2 * b),
        (-3 * a, 0), (-2 * a, -2 * b), (0, -3 * b), (2 * a, -2 * b),
    )
    poses = poses[phase:] + poses[:phase]
    vx, vy = poses[0]
    state = (x, y, cruise + vx, vy, 0, 0)
    schedule = tuple(
        _step(u - s, v - t)
        for (s, t), (u, v) in zip(poses, poses[1:] + poses[:1])
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Advance every frame and sample its endpoint once."""
    if not ticks:
        return state
    x, y, vx, vy, total_x, total_y = state
    kicks = tuple((step[2][-1], step[3][-1]) for step in schedule)
    full, tail = divmod(ticks, len(kicks))
    for _ in range(full):
        for ax, ay in kicks:
            vx += ax
            vy += ay
            x += vx
            y += vy
            total_x += x
            total_y += y
    for ax, ay in kicks[:tail]:
        vx += ax
        vy += ay
        x += vx
        y += vy
        total_x += x
        total_y += y
    return x, y, vx, vy, total_x, total_y
