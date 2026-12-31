"""Horizontal positions for three layers of a rolling backdrop."""

NAMES = (
    "speed", "ramp",
    "old_clouds", "clouds",
    "old_hills", "hills",
    "old_trees", "trees",
)
SOURCE = (
    "speed += ramp\n"
    "old_clouds, clouds = clouds, clouds - speed\n"
    "old_hills, hills = hills, hills - 2 * speed\n"
    "old_trees, trees = trees, trees - 4 * speed"
)


def generate(seed):
    """Start each layer at a pixel boundary with a consistent prior position."""
    speed = 16 * (seed % 49 - 24)
    ramp = seed % 5 - 2
    clouds = -256 * ((173 * seed + 47) % 1920)
    hills = -256 * ((293 * seed + 191) % 1536)
    trees = -256 * ((419 * seed + 263) % 1024)
    return (
        speed, ramp,
        clouds + speed, clouds,
        hills + 2 * speed, hills,
        trees + 4 * speed, trees,
    )


def direct(state, ticks):
    speed, ramp, old_clouds, clouds, old_hills, hills, old_trees, trees = state
    for _ in range(ticks):
        speed += ramp
        old_clouds, clouds = clouds, clouds - speed
        old_hills, hills = hills, hills - 2 * speed
        old_trees, trees = trees, trees - 4 * speed
    return speed, ramp, old_clouds, clouds, old_hills, hills, old_trees, trees
