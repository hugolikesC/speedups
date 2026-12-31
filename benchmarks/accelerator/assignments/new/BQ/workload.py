"""Track the horizontal placement of three layers in a backdrop pan."""

from random import Random


NAMES = ("cloud_x", "ridge_x", "fence_x", "pan", "ramp", "wind")
SOURCE = """pan += ramp
cloud_x += wind - pan
ridge_x -= 2 * pan
fence_x -= 4 * pan"""


def generate(seed):
    rng = Random(seed)
    cloud_x = rng.randint(-61440, 61440)
    ridge_x = rng.randint(-61440, 61440)
    fence_x = rng.randint(-61440, 61440)
    pan = rng.randint(-48, 48)
    ramp = rng.randint(-1, 1)
    wind = rng.randint(-8, 8)
    return cloud_x, ridge_x, fence_x, pan, ramp, wind


def direct(state, ticks):
    cloud_x, ridge_x, fence_x, pan, ramp, wind = state
    for _ in range(ticks):
        pan += ramp
        cloud_x += wind - pan
        ridge_x -= 2 * pan
        fence_x -= 4 * pan
    return cloud_x, ridge_x, fence_x, pan, ramp, wind
