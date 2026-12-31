"""Fast storage occupied by original footage versus proxy editing."""

from random import Random


def _shoot_day(rng):
    # Dialogue, action and interview days differ in the use of the second
    # camera and in how much real recording time is spent on slow motion.
    a_minutes, b_percent, fast_limit = rng.choice((
        ((45, 100), (0, 65), 5),
        ((25, 85), (40, 95), 45),
        ((90, 180), (70, 100), 0),
    ))
    a = rng.randint(*a_minutes) * 60 + rng.randrange(60)
    b = a * rng.randint(*b_percent) // 100
    fast_a = a * rng.randint(0, fast_limit) // 100
    fast_b = b * rng.randint(0, fast_limit) // 100
    return a, fast_a, b, fast_b


def _profile(rng, minimum, maximum):
    # Both original rates are per second on set. Proxies are measured
    # per playback second after conforming the high frame rate material.
    normal = rng.randint(minimum, maximum)
    factor = rng.choice((2, 2, 4, 5))
    fast = normal * factor * rng.randint(75, 100) // 100
    proxy = normal // 40 + rng.randint(1, 3)
    return normal, fast, factor, proxy


def _edit_job(rng):
    # A quick turnaround can occupy shared staging for the entire edit.
    if rng.randrange(4) == 0:
        suites, days = 1, rng.randint(1, 4)
    else:
        suites, days = rng.randint(1, 4), rng.randint(7, 60)
    copies = rng.choice((1, 1, 1, 2))
    return suites, days, copies, rng.randint(1, min(4, days))


def _volumes(camera, offset):
    total = ("col", 0, offset)
    fast = ("col", 0, offset + 1)
    normal = ("-", total, fast)
    original = ("+", ("*", normal, ("col", camera, 0)),
                ("*", fast, ("col", camera, 1)))
    playback = ("+", normal, ("*", fast, ("col", camera, 2)))
    proxy = ("*", playback, ("col", camera, 3))
    return original, proxy


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    days = tuple(_shoot_day(rng) for _ in range(n))
    camera_a = tuple(_profile(rng, 80, 300) for _ in range((n + 7) // 8))
    camera_b = tuple(_profile(rng, 35, 180) for _ in range((n + 11) // 12))
    jobs = tuple(_edit_job(rng) for _ in range((n + 3) // 4))

    original_a, proxy_a = _volumes(1, 0)
    original_b, proxy_b = _volumes(2, 2)
    originals = ("+", original_a, original_b)
    proxies = ("+", proxy_a, proxy_b)
    suite_days = ("*", ("col", 3, 0), ("col", 3, 1))
    stage_days = ("*", ("col", 3, 2), ("col", 3, 3))
    released = ("*", originals, ("-", suite_days, stage_days))
    savings = ("-", released, ("*", proxies, suite_days))
    return (days, camera_a, camera_b, jobs), savings
