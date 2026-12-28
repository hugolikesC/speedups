"""Place captioned photos in the two-page sections of a print catalogue."""

from random import Random


_PAGE = 648
_SECTIONS = (
    ("intro0", "photo0", "width0", "style0"),
    ("intro1", "photo1", "width1", "style1"),
    ("intro2", "photo2", "width2", "style2"),
    ("intro3", "photo3", "width3", "style3"),
    ("intro4", "photo4", "width4", "style4"),
    ("intro5", "photo5", "width5", "style5"),
    ("intro6", "photo6", "width6", "style6"),
    ("intro7", "photo7", "width7", "style7"),
    ("intro8", "photo8", "width8", "style8"),
    ("intro9", "photo9", "width9", "style9"),
    ("intro10", "photo10", "width10", "style10"),
    ("intro11", "photo11", "width11", "style11"),
)
_STYLES = (
    (),
    ("fine_pitch", "fine_leading", "fine_gap"),
    ("body_pitch", "body_leading", "body_gap"),
    ("large_pitch", "large_leading", "large_gap"),
)


def label():
    return "Photo catalogue caption pagination"


def score(item, read):
    """Natural bottom of the proposed panel in continuous document points."""
    section, count = divmod(item, 256)
    intro, photo, width, style = _SECTIONS[section]
    bottom = 2 * section * _PAGE + read(intro) + read(photo)
    if count and read("captions"):
        face = read(style)
        if face:
            pitch, leading, gap = _STYLES[face]
            per_line = read(width) // read(pitch)
            lines = (count + per_line - 1) // per_line
            bottom += read(gap) + lines * read(leading)
    return bottom


def post(value):
    """One-based placement page, with an exact fit staying on this page."""
    return (value + _PAGE - 1) // _PAGE


def _fit_count(values, section):
    """How many caption lengths starting with zero fit the first page?"""
    intro, photo, width, style = _SECTIONS[section]
    room = _PAGE - values[intro] - values[photo]
    if room < 0:
        return 0
    face = values[style]
    if not face or not values["captions"]:
        return 256
    pitch, leading, gap = _STYLES[face]
    lines = (room - values[gap]) // values[leading]
    if lines <= 0:
        return 1  # An empty caption has no gap.
    return min(256, 1 + lines * (values[width] // values[pitch]))


def special(payload):
    """Maintain the boundary between first-page and second-page placements."""
    initial, frames = payload
    values = dict(initial)
    owner = {key: j for j, keys in enumerate(_SECTIONS) for key in keys}
    sections = range(len(_SECTIONS))
    cuts = [0] * len(_SECTIONS)
    pages = bytearray()
    for j in sections:
        pages.extend(bytes((2*j + 2,)) * 256)
    lookup = pages.__getitem__
    previous = None
    answers = []
    for changes, items in frames:
        rebuild = previous is None
        touched = {}
        for key, value in changes:
            if values[key] == value:
                continue
            values[key] = value
            if key in owner:
                touched[owner[key]] = None
            else:
                rebuild = True  # Shared switch or font metric.

        changed = False
        targets = sections if rebuild else touched
        for j in targets:
            before = cuts[j]
            after = _fit_count(values, j)
            if before == after:
                continue
            cuts[j] = after
            changed = True
            base = 256 * j
            if before < after:
                pages[base+before:base+after] = bytes((2*j + 1,)) * (after-before)
            else:
                pages[base+after:base+before] = bytes((2*j + 2,)) * (before-after)
        if changed or items != previous:
            reply = tuple(map(lookup, items))
        answers.append(reply)
        previous = items
    return tuple(answers)


def _pick(rng, choices):
    return choices[int(rng.random() * len(choices))]


def _panels(rng):
    fields = []
    for keys in _SECTIONS:
        dimensions = (_pick(rng, range(276, 493, 12)), _pick(rng, range(144, 301, 12)),
                      _pick(rng, (144, 180, 216, 252, 288, 360)),
                      _pick(rng, (0, 1, 2, 2, 2, 3)))
        fields.extend(zip(keys, dimensions))
    return tuple(fields)


def _initial(rng):
    return (("captions", 1),
            ("fine_pitch", 5), ("fine_leading", 10), ("fine_gap", 4),
            ("body_pitch", 7), ("body_leading", 13), ("body_gap", 6),
            ("large_pitch", 9), ("large_leading", 17), ("large_gap", 8)) + _panels(rng)


def _length(rng):
    return 0 if rng.random() < 0.06 else _pick(rng, range(22, 246))


def _ordinary(rng):
    initial = _initial(rng)
    master = [_length(rng) for _ in _SECTIONS]
    editions = [[_length(rng) if rng.random() < 0.08 else size for size in master]
                for _ in range(16)]
    frames = []
    for turn in range(32):
        stage = turn % 8
        changes = ()
        if stage == 0 and turn:
            changes = (("body_leading", _pick(rng, range(11, 16))),)
        elif stage == 1:
            changes = ((_pick(rng, _SECTIONS)[0], _pick(rng, range(276, 493, 12))),)
        elif stage == 2:
            for _ in range(3):
                _pick(rng, editions)[_pick(rng, range(12))] = _length(rng)
        elif stage == 3:
            changes = ((_pick(rng, _SECTIONS)[1], _pick(rng, range(144, 301, 12))),)
        elif stage == 4:
            changes = ((_pick(rng, _SECTIONS)[2], _pick(rng, (180, 216, 288, 360))),)
        elif stage == 5:
            changes = ((_pick(rng, _SECTIONS)[3], _pick(rng, range(4))),)
        elif stage in (6, 7):
            changes = (("captions", stage-6),)
        items = tuple(j*256 + size for edition in editions for j, size in enumerate(edition))
        frames.append((changes, items))
    return initial, tuple(frames)


def _adverse(rng):
    initial = _initial(rng)
    frames = []
    for turn in range(36):
        # Compare alternate layouts across freshly supplied sets of editions.
        changes = _panels(rng) if turn else ()
        editions = _pick(rng, range(8, 13))
        items = tuple(j*256 + _length(rng) for _ in range(editions) for j in range(12))
        frames.append((changes, items))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}
