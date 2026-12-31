"""Uncompressed preview traffic for concert program layout tests."""

from random import Random


SOURCE = "sum(header + detail * (focus_end - focus_start + 1) + thumb * ((focus_start - first) + (last - focus_end)) for last in range(n) for focus_end in range(last + 1) for focus_start in range(focus_end + 1) for first in range(focus_start + 1))"


def generate(seed, n):
    """Choose a portrait RGB proof size and thumbnail reduction per job."""
    rng = Random(0 if seed is None else seed)
    width = 16 * rng.randint(16, 28)
    height = 3 * width // 2
    scale = rng.choice((4, 8))
    return {
        "n": n,
        "header": 8 * rng.randint(4, 16),
        "detail": 3 * width * height,
        "thumb": 3 * (width // scale) * (height // scale),
    }


def direct(params):
    n = params["n"]
    header = params["header"]
    detail = params["detail"]
    thumb = params["thumb"]
    return sum(header + detail * (focus_end - focus_start + 1) + thumb * ((focus_start - first) + (last - focus_end)) for last in range(n) for focus_end in range(last + 1) for focus_start in range(focus_end + 1) for first in range(focus_start + 1))


def specialist(params):
    """Sum over the five exchangeable gaps around four ordered endpoints."""
    n = params["n"]
    # Each proof includes a header, one required detail page and three
    # internal gaps. One gap adds detail pages and two add thumbnails.
    weight = 5 * params["header"] + (n + 4) * params["detail"] + 2 * (n - 1) * params["thumb"]
    return n * (n + 1) * (n + 2) * (n + 3) * weight // 120
