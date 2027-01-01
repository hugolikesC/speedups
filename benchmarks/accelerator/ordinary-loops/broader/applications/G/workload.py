"""Count images that need a suffix when merging camera cards into one folder.

The manifest lists one relative ASCII path per line in copy order. Each image
gets a caption file named from its stem, so IMG_0123.JPG and img_0123.CR3
collide even with different extensions. The destination ignores letter case.
It reserves every original stem for its first image and chooses fresh suffixes
for later copies. The result counts renamed images, once each.
"""

from random import Random


_CAMERAS = (("IMG_", "CR3"), ("DSC_", "NEF"), ("P", "ORF"), ("Frame.", "DNG"))


def generate(seed, n):
    rng = Random(seed)
    paths = []
    card = 0
    while len(paths) < n:
        card += 1
        prefix, raw = rng.choice(_CAMERAS)
        start = rng.randrange(10000)
        # Counters wrap and different cards can cover the same shot numbers.
        for shot in range(start, start + rng.randint(24, 120)):
            if len(paths) == n:
                break
            stem = f"{prefix}{shot % 10000:04d}"
            paths.append(f"card{card:04d}/{stem}.JPG")
            # Keep the raw original alongside selected JPEG exports.
            if len(paths) < n and rng.randrange(4) == 0:
                paths.append(f"card{card:04d}/{stem.lower()}.{raw}")
    return ("\n".join(paths),)


def total(manifest):
    seen = set()
    renamed = 0
    for path in manifest.splitlines():
        name = path.rsplit("/", 1)[-1]
        stem = name.rsplit(".", 1)[0].lower()
        if stem in seen:
            renamed += 1
        else:
            seen.add(stem)
    return renamed


def check(manifest):
    # Each group of k equal stems has k - 1 equal adjacent pairs after sorting.
    stems = []
    for path in manifest.splitlines():
        name = path.rpartition("/")[2]
        stem, dot, _ = name.rpartition(".")
        stems.append((stem if dot else name).upper())
    stems.sort()
    return sum(a == b for a, b in zip(stems, stems[1:]))
