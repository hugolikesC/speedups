"""Choose a single-line font size for each caption in a package print run."""

from bisect import bisect_right
from operator import itemgetter
from random import Random


# One stock width, two equal margins and an optional inline icon per template.
_FIELDS = (
    ("stock0", "inset0", "inline0", "icon0"),
    ("stock1", "inset1", "inline1", "icon1"),
    ("stock2", "inset2", "inline2", "icon2"),
    ("stock3", "inset3", "inline3", "icon3"),
    ("stock4", "inset4", "inline4", "icon4"),
    ("stock5", "inset5", "inline5", "icon5"),
    ("stock6", "inset6", "inline6", "icon6"),
    ("stock7", "inset7", "inline7", "icon7"),
)
_SIZES = (0, 16, 20, 24, 28, 32, 36, 40, 48)
_SPANS = 1024
_UNITS = 32


def label():
    return "Package label font fitting"


def score(item, read):
    """Largest whole number of dots per em that fits this line."""
    profile, offset = divmod(item, _SPANS)
    stock, inset, inline, icon = _FIELDS[profile // 2]
    width = read(stock) - 2 * read(inset)
    if profile % 2 and read(inline):
        width -= read(icon)
    return (width * _UNITS) // (offset + 1)


def post(value):
    """Choose an available font size. Zero sends this caption to multiline layout."""
    return _SIZES[bisect_right(_SIZES, value, 1) - 1]


def _settings(rng):
    fields = []
    for stock, inset, inline, icon in _FIELDS:
        fields.extend(((stock, rng.randrange(28, 85) * 8),
                       (inset, rng.randint(6, 28)),
                       (inline, rng.randrange(2)),
                       (icon, rng.randrange(6, 19) * 4)))
    return tuple(fields)


def _edit(rng):
    stock, inset, inline, icon = rng.choice(_FIELDS)
    choice = rng.randrange(5)
    if choice == 0:
        return ((stock, rng.randrange(28, 85) * 8), (inset, rng.randint(6, 28)))
    if choice == 1:
        return ((inline, rng.randrange(2)),)
    if choice == 2:
        return ((icon, rng.randrange(6, 19) * 4),)
    if choice == 3:
        return ((inset, rng.randint(6, 28)),)
    return ()


def _caption(rng):
    template = rng.randrange(len(_FIELDS))
    has_icon = int(rng.randrange(3) == 0)
    # Short and long titles surround a more common middle range of widths.
    advance = rng.randint(80, 512) + rng.randint(80, 512)
    return (2 * template + has_icon) * _SPANS + advance - 1


def _stream(rng, proofs):
    initial = _settings(rng)
    catalog = () if proofs else tuple(_caption(rng) for _ in range(48))
    frames = []
    for turn in range(32):
        if proofs:
            changes = _settings(rng) if turn else ()
        else:
            changes = _edit(rng)
        count = rng.randint(136, 208)
        items = []
        while len(items) < count:
            if catalog and rng.randrange(3) == 0:
                copies = min(rng.randint(2, 6), count - len(items))
                items.extend([rng.choice(catalog)] * copies)
            else:
                items.append(_caption(rng))
        frames.append((changes, tuple(items)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}


class _FontBlocks(dict):
    """One local block of final font choices per usable width."""

    def __missing__(self, width):
        budget = width * _UNITS
        parts = []
        filled = 0
        for size in reversed(_SIZES[1:]):
            # For this size, advances 1 through end fit. Larger sizes have
            # already claimed the initial segment through filled.
            end = min(_SPANS, budget // size)
            if end > filled:
                parts.append(bytes((size,)) * (end - filled))
                filled = end
                if end == _SPANS:
                    break
        if filled < _SPANS:
            parts.append(bytes(_SPANS - filled))
        block = b"".join(parts)
        self[width] = block
        return block


def special(payload):
    """Compile each distinct effective width and gather this frame's choices."""
    initial, frames = payload
    settings = dict(initial)
    blocks = _FontBlocks()
    previous = []
    answers = []
    for changes, items in frames:
        if changes or not previous:
            settings.update(changes)
            current = []
            for stock, inset, inline, icon in _FIELDS:
                width = settings[stock] - 2 * settings[inset]
                plain = blocks[width]
                current.append(plain)
                current.append(blocks[width - settings[icon]] if settings[inline] else plain)
            if current != previous:
                lookup = b"".join(current)
                previous = current
        # Multiple indices produce a fresh tuple of integers in request order.
        answers.append(itemgetter(*items)(lookup))
    return tuple(answers)
