"""Synthetic paint batches, spray panels and inspection records."""

from random import Random


def _deviation(rng, center):
    return max(-2, min(2, center + rng.choice((-1, 0, 0, 1))))


def generate(seed, n):
    """Build an export ending after the nth shade reading."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    rng = Random(seed)
    batches, panels, shades, gloss, samples = [], [], [], [], []
    while len(shades) < n:
        batch = len(batches) + 1
        booth = rng.randrange(1, 7)
        formula = rng.choice((101, 101, 102, 103, 201, 202, 202, 203))
        batches.append((1, batch, formula, booth))

        # Metallic formulas use an additional viewing angle.
        angles = (15, 45, 110) if formula >= 200 else (45, 110)
        mix_shift = rng.choice((-1, 0, 0, 0, 1))
        checks = 0
        panel_count = rng.randint(2, 5)
        for rack in range(1, panel_count + 1):
            if len(shades) == n:
                break
            panel = len(panels) + 1
            panels.append((1, rack, batch, panel))
            if checks < 3 and (rack == 1 or rng.randrange(3) == 0):
                checks += 1
                samples.append((1, rack, _deviation(rng, mix_shift), batch))

            film_shift = _deviation(rng, mix_shift)
            views = angles[:n - len(shades)]
            meter = rng.randrange(1, 5)
            for angle in views:
                shades.append((_deviation(rng, film_shift), panel, angle, meter))

            # A nonzero first gloss deviation makes a second spot more likely.
            gauge = rng.randrange(1, 4)
            first = _deviation(rng, film_shift)
            gloss.append((first, gauge, panel, 1))
            if len(views) >= 2 and rng.randrange(4) < (3 if first else 1):
                gloss.append((_deviation(rng, film_shift), gauge, panel, 2))

    tables = tuple(map(tuple, (batches, panels, shades, gloss, samples)))
    edges = ((0, 1, 2), (1, 3, 1), (1, 3, 2), (0, 1, 3))
    return tables, edges, 3
