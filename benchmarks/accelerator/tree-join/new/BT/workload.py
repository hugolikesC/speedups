"""Synthetic archive of telescope visits and compatible reduction inputs."""

from math import isqrt
from random import Random


def _observations(rng, n, targets, cameras, bands):
    # Each target keeps one band. A night uses a single camera.
    preferred = tuple(rng.randrange(bands) for _ in targets)
    monitored = tuple(t for priority, _, t, _ in targets if priority == 2)
    night = 0
    remaining = 0
    for i in range(n):
        if not remaining:
            night += 1
            camera = rng.randrange(cameras)
            remaining = rng.randrange(16, 41)
        remaining -= 1
        if i < len(targets):
            target, weight = i, -1
        else:
            if monitored and rng.randrange(3) == 0:
                target = rng.choice(monitored)
            else:
                target = rng.randrange(len(targets))
            weight = 0 if rng.randrange(15) == 0 else 1
        yield weight, target, camera * bands + preferred[target], night


def _library(rng, n, keys, options):
    # Every key has a usable primary record. Some alternatives are flagged.
    capacity = n // keys
    for key in range(keys):
        for version in range(min(capacity, rng.choice(options))):
            usable = 0 if version and rng.randrange(10) == 0 else 1
            yield usable, key, version


def generate(seed, n):
    """Build the target catalogue, visits, camera setups and supporting records."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 observations")
    rng = Random(seed)
    target_count = max(1, n // 5)
    fields = (target_count + 2) // 3
    programs = min(16, (fields + 4) // 5)
    cameras = min(6, max(1, isqrt(n // 12)))
    bands = min(5, max(1, n // (3 * cameras)))

    # Priority, field, target, survey program.
    targets = tuple(
        (2 if rng.randrange(5) == 0 else 1, t // 3, t, (t // 3) % programs)
        for t in range(target_count)
    )
    visits = tuple(_observations(rng, n, targets, cameras, bands))
    setups = tuple(
        (1, camera, band, camera * bands + band)
        for camera in range(cameras)
        for band in range(bands)
    )
    # Comparison stars belong to the field, flats to the full setup, biases to the camera.
    stars = tuple(
        (ok, 4 * field + star, rng.randrange(10, 18), field)
        for ok, field, star in _library(rng, n, fields, (1, 2, 2, 3, 3, 4))
    )
    flats = tuple(
        (ok, version, setup, setup // bands)
        for ok, setup, version in _library(rng, n, len(setups), (1, 1, 2, 2, 3))
    )
    biases = tuple(
        (ok, camera, version, rng.randrange(8, 33))
        for ok, camera, version in _library(rng, n, cameras, (1, 1, 2, 3))
    )
    tables = (targets, visits, setups, stars, flats, biases)
    edges = ((0, 2, 1), (1, 2, 3), (0, 1, 3), (2, 3, 2), (2, 1, 1))
    return tables, edges, 3
