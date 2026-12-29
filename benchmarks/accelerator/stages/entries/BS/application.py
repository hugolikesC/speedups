"""Turn wall art catalog records into category labels for a print shop."""

_COLLECTIONS = ("fine-lines", "bold-grids", "night-sky", "city-blocks",
                "color-fields", "wave-forms", "open-circles", "cut-shapes")
_PALETTES = ("navy-blue", "warm-gray", "dusty-pink", "brick-red",
             "deep-teal", "bright-gold", "smoke-black", "soft-white")
_MEDIA = ("matte-paper", "gloss-paper", "satin-paper", "fine-grain",
          "foam-board", "canvas-wrap", "metal-panel", "clear-panel")
_SIZES = ("105x148", "148x210", "210x297", "297x420",
          "420x594", "594x841", "150x150", "200x200",
          "300x300", "400x400", "200x300", "300x200",
          "300x400", "400x300", "500x700", "700x500")


def label():
    return "Wall art catalog categories and print sizes"


def make(seed, n, k):
    """Assign distinct print IDs to a recurring selection of categories."""
    if not n:
        return ()
    # The four coordinates occupy 8 * 8 * 8 * 16 slots. An odd step
    # visits them all, with the seed varying both the origin and step.
    step = 1 + 16 + 128 + 1024 + 2 * seed
    categories = []
    for residue in range(k):
        slot = (seed + step * residue) % 8192
        slot, size = divmod(slot, 16)
        slot, medium = divmod(slot, 8)
        collection, palette = divmod(slot, 8)
        path = f"{_COLLECTIONS[collection]}>{_PALETTES[palette]}>{_MEDIA[medium]}"
        categories.append(f"{path}@{_SIZES[size]}")
    first = (seed - 1) * 8192 + 1
    return tuple(f"{categories[i % k]}#P{first + i:013d}" for i in range(n))


def prepare(item):
    """Extract the ASCII category key used by the catalog index."""
    return item.partition("#")[0].encode("ascii")


def _title(path):
    return path.replace("-", " ").replace(">", " > ").title()


def _cm(mm):
    whole, tenth = divmod(int(mm), 10)
    return f"{whole}.{tenth}" if tenth else str(whole)


def _size_label(size):
    width, _, height = size.partition("x")
    return f" > {_cm(width)} x {_cm(height)} cm"


def finish(value):
    """Render an index key as a breadcrumb with dimensions in centimeters."""
    path, _, size = value.decode("ascii").partition("@")
    return _title(path) + _size_label(size)


def fast(items):
    """Reuse both complete categories and independent parts of new ones."""
    labels = {}
    titles = {}
    sizes = {}
    result = []
    for item in items:
        key = item.partition("#")[0]
        text = labels.get(key)
        if text is None:
            path, _, size = key.partition("@")
            title = titles.get(path)
            if title is None:
                title = titles[path] = _title(path)
            suffix = sizes.get(size)
            if suffix is None:
                suffix = sizes[size] = _size_label(size)
            text = labels[key] = title + suffix
        result.append(text)
    return tuple(result)
