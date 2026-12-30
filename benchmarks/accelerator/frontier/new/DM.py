"""Blind review of three width variants per type family."""
import random


TITLE = "Font specimens for a bilingual booklet reprint"
DESCRIPTION = (
    "A design studio shortlists up to twelve font specimens for a bilingual booklet reprint. "
    "It favors fewer missing glyphs, then the smallest change from the original proof's 42 lines."
)


def make(n, seed):
    rng = random.Random(seed)
    proofs = []
    for i in range(n):
        family, variant = divmod(i, 3)
        if variant == 0:
            # Width variants share the same set of glyphs.
            missing = rng.choice((0, 0, 0, 0, 1, 2, 3, 6))
            normal_lines = rng.randint(36, 48)
        width_percent = (90, 100, 110)[variant]
        lines = (normal_lines * width_percent + 50) // 100
        proofs.append((missing, lines, f"F{family + 1:04d}", width_percent))
    return tuple(proofs)


def primary(row):
    return row[0]


def secondary(row):
    return abs(row[1] - 42)


def limit(n):
    return min(n, 12)
