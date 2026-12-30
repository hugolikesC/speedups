from random import Random

TITLE = "Stereo render queue by batch and frame"
DESCRIPTION = (
    "Shuffled stereo render jobs are sorted by increasing batch and frame numbers, "
    "keeping arrival order when both views of a frame are queued."
)


def make(n, seed):
    rng = Random(seed)
    batch = rng.randrange(1000, 10000)
    jobs = []
    while n:
        # Each nonfinal batch takes whole frames and leaves at least 16 jobs.
        size = n if n <= 64 else 2 * rng.randint(8, min(32, (n - 16) // 2))
        first_frame = rng.randrange(1, 4000)
        for i in range(size):
            eye = "left" if i % 2 == 0 else "right"
            jobs.append((batch, first_frame + i // 2, eye))
        batch += 1
        n -= size
    rng.shuffle(jobs)
    return tuple(jobs)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
