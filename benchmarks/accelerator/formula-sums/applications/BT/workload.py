"""Staff seconds saved by adopting a test recorder in a device lab.

Release zero starts with a set of device models and regression tests.
Each subsequent release adds models and tests. Every test runs once on
each model, so the number of runs per release grows quadratically.

During training the team still does its manual checks. Each release adds
a lesson and a review of every recording. After training the recorder
saves staff time per run but still needs setup once per release. Negative
savings mean the team spent extra time compared with manual checks.
"""

from random import Random


def generate(seed, n, h):
    """Plan n releases. The lab uses only the release axis."""
    rng = Random(seed)
    # Train for roughly half the rollout, with up to one tenth of the
    # releases moved either way. A single release is a training release.
    training = n - n//2 + rng.randint(-1, 1)*(n//10)
    params = {
        "n": n,
        "training": training,
        "models": rng.randint(4, 12),
        "newmodels": rng.randint(1, 2),
        "tests": rng.randint(9, 26),
        "newtests": rng.randint(1, 4),
        "lesson": rng.randint(300, 900),
        "review": rng.randint(15, 35),
        "saving": rng.randint(5, 16),
        "setup": rng.randint(60, 150),
    }
    source = (
        "sum(-lesson - review * (models + newmodels * x) * (tests + newtests * x) "
        "if x < training else "
        "saving * (models + newmodels * x) * (tests + newtests * x) - setup "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    n, training = params["n"], params["training"]
    models, newmodels = params["models"], params["newmodels"]
    tests, newtests = params["tests"], params["newtests"]
    lesson, review = params["lesson"], params["review"]
    saving, setup = params["saving"], params["setup"]
    seconds = 0
    for x in range(n):
        runs = (models + newmodels*x) * (tests + newtests*x)
        if x < training:
            seconds += -lesson - review*runs
        else:
            seconds += saving*runs - setup
    return seconds
