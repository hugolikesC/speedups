"""Exact storage total for the four-table lamp catalogue."""

from bisect import bisect_left
from operator import itemgetter


def solve(data):
    fixtures = data["fixtures"]
    shades = data["shades"]
    finishes = data["finishes"]
    scenes = data["scenes"]
    if not fixtures or not shades or not finishes or not scenes:
        return 0

    # One count and one sum of map sizes per finish family.
    families = {}
    for family, colour, normal, roughness in finishes:
        count, size = families.get(family, (0, 0))
        families[family] = count + 1, size + colour + normal + roughness

    # Repeat each fixture's assets for every compatible material variant.
    fittings = {}
    for fitting, family, mesh, texture in fixtures:
        variants = families.get(family)
        if variants is not None:
            count, size = variants
            old_count, old_size = fittings.get(fitting, (0, 0))
            fittings[fitting] = (
                old_count + count,
                old_size + size + count * (mesh + texture),
            )
    if not fittings:
        return 0

    # A single shade only needs a scan, even for a large scene table.
    if len(shades) == 1:
        fitting, diameter, shell, fabric = shades[0]
        parts = fittings.get(fitting)
        if parts is None:
            return 0
        count, size = parts
        base = size + count * (shell + fabric)
        copies = 4 * count
        total = 0
        for limit, views, width, height in scenes:
            if diameter <= limit:
                total += base + copies * views * width * height
        return total

    # images[k] covers the k widest scenes. Retain every equal limit.
    limits = []
    images = [0]
    accumulated = 0
    for limit, views, width, height in sorted(scenes, key=itemgetter(0), reverse=True):
        limits.append(limit)
        accumulated += 4 * views * width * height
        images.append(accumulated)
    limits.reverse()

    total = 0
    m = len(limits)
    for fitting, diameter, shell, fabric in shades:
        parts = fittings.get(fitting)
        if parts is not None:
            k = m - bisect_left(limits, diameter)
            if k:
                count, size = parts
                total += k * (size + count * (shell + fabric)) + count * images[k]
    return total
