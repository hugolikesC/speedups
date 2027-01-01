"""Count renamed images by subtracting the number of distinct stems.

Each stem keeps exactly one original name, independent of copy order.
Lowercase the ASCII manifest in one pass before splitting it into lines.
Taking the basename first keeps dots in folder names out of the stem rule.
"""


def total(manifest):
    lines = manifest.lower().splitlines()
    stems = {path.rpartition("/")[2].rsplit(".", 1)[0] for path in lines}
    return len(lines) - len(stems)
