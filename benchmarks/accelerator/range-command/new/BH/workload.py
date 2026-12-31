"""Total stagger penalty across candidate launch windows for two batch jobs."""

SOURCE = "sum(weight * (release + delay - first - target) * (release + delay - first - target) for release in range(n) for slack in range(n) for delay in range(slack + 1) for first in range(release + delay + 1))"


def generate(seed, n):
    settings, target = divmod(seed, 9)
    return {"n": n, "target": target, "weight": 1 + settings % 5}


def direct(params):
    n = params["n"]
    target = params["target"]
    weight = params["weight"]
    return sum(
        weight * (release + delay - first - target) * (release + delay - first - target)
        for release in range(n)
        for slack in range(n)
        for delay in range(slack + 1)
        for first in range(release + delay + 1)
    )


def specialist(params):
    """Sum squared errors using the count and first two gap moments."""
    n = params["n"]
    target = params["target"]
    # For a fixed delay, n-delay choices of slack admit every gap from
    # zero through release+delay. Summing 1, gap and gap squared gives
    # these moments after removing the common factor n^2*(n+1)/360.
    count = 30 * (5 * n + 1)
    first = 15 * (n - 1) * (5 * n + 2)
    second = (n - 1) * (56 * n * n + 15 * n - 14)
    error = second + target * (target * count - 2 * first)
    return params["weight"] * n * n * (n + 1) * error // 360
