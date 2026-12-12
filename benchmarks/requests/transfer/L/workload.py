"""A scrolling proof of captions on a fixed-pitch typesetting grid."""

from operator import itemgetter
from random import Random


_STYLES = 6
_BLOCKS = 72
_FIRST = 1 + 6 * _STYLES    # First block input after the canvas and styles.
_QUESTIONS = 11            # Per block, following one measure question per style.


def _measure(canvas, inset, scale):
    return max(12, (canvas - 2 * inset) // scale)


def _wrap(text, width):
    """Greedy fit, with a hard break when even the first word is too long."""
    lines = []
    while len(text) > width:
        space = text.rfind(" ", 0, width + 1)
        if space < 0:
            lines.append(text[:width])
            text = text[width:]
        else:
            lines.append(text[:space])
            text = text[space + 1:]
    lines.append(text)
    return lines


def _show(lines, width, alignment, hidden, marker):
    if hidden:
        lines = lines[:-hidden]
        last = lines[-1]
        available = width - len(marker)
        if len(last) > available:
            space = last.rfind(" ", 0, available + 1)
            last = last[:space if space >= 0 else available]
        lines[-1] = last + marker
    if lines[0] and alignment == "center":
        return [s.rjust((width + len(s)) // 2) for s in lines]
    if lines[0] and alignment == "right":
        return [s.rjust(width) for s in lines]
    return lines


def _compute(q, read, ask):
    if q < _STYLES:
        style = 1 + 6 * q
        return _measure(read(0), read(style), read(style + 1))

    block, key = divmod(q - _STYLES, _QUESTIONS)
    row = _FIRST + 3 * block
    base = q - key
    if key == 0:
        text = " ".join(read(row).split())
        caps = 1 + 6 * read(row + 1) + 2
        return text.upper() if read(caps) else text
    if key == 1:
        override = read(row + 2)
        return ask(read(row + 1)) if override is None else override
    if key == 2:
        return "\n".join(_wrap(ask(base), ask(base + 1)))
    if key == 3:
        return ask(base + 2).count("\n") + 1
    if key == 4:
        limit = 1 + 6 * read(row + 1) + 4
        return max(0, ask(base + 3) - read(limit))
    if key == 5:
        raw = ask(base + 2)
        if not raw:
            return ""
        style = 1 + 6 * read(row + 1)
        hidden = ask(base + 4)
        align = read(style + 3)
        if not hidden and align == "left":
            return raw
        marker = read(style + 5) if hidden else ""
        return "\n".join(_show(raw.split("\n"), ask(base + 1), align, hidden, marker))
    visible = ask(base + 3) - ask(base + 4)
    if key == 6:
        return visible * read(1 + 6 * read(row + 1) + 1)
    line = key - 7
    if line >= visible:
        return None
    return ask(base + 5).split("\n")[line]


class _Preview:
    """Materialize a requested block once and keep all its scalar answers."""

    def __init__(self, initial, count):
        self.data = list(initial)
        self.answers = [None] * count
        self.members = [set() for _ in range(_STYLES)]
        self.flow = set()
        self.clipped = set()
        self.wraps = [None] * _BLOCKS
        self.dirty = set(range(_BLOCKS))
        self.owner = [-1] * _STYLES
        for block in range(_BLOCKS):
            row = _FIRST + 3 * block
            self.members[initial[row + 1]].add(block)
            if initial[row + 2] is None:
                self.flow.add(block)
            self.owner.extend([block] * _QUESTIONS)
        for sid in range(_STYLES):
            self._resize(sid)

    def _resize(self, sid):
        pos = 1 + 6 * sid
        width = _measure(self.data[0], self.data[pos], self.data[pos + 1])
        if width != self.answers[sid]:
            self.answers[sid] = width
            self.dirty.update(self.members[sid] & self.flow)

    def _change(self, pos, value):
        old = self.data[pos]
        if old == value:
            return
        self.data[pos] = value
        if pos >= _FIRST:
            block, field = divmod(pos - _FIRST, 3)
            if field == 1:
                self.members[old].remove(block)
                self.members[value].add(block)
            elif field == 2:
                if value is None:
                    self.flow.add(block)
                else:
                    self.flow.discard(block)
            self.dirty.add(block)
        elif pos == 0:
            for sid in range(_STYLES):
                self._resize(sid)
        else:
            sid, field = divmod(pos - 1, 6)
            if field < 2:
                self._resize(sid)
            if field == 5:
                # A marker cannot change how much text fits before clipping.
                self.dirty.update(self.members[sid] & self.clipped)
            elif field:
                # Scale affects height even for a local width override.
                self.dirty.update(self.members[sid])

    def _refresh(self, block):
        row = _FIRST + 3 * block
        source, sid, override = self.data[row:row + 3]
        style = 1 + 6 * sid
        scale, caps, align, limit, marker = self.data[style + 1:style + 6]
        width = self.answers[sid] if override is None else override
        # Changing alignment, the line limit or the marker preserves line breaks.
        key = (source, caps, width)
        cached = self.wraps[block]
        if cached is None or key != cached[0]:
            text = " ".join(source.split())
            if caps:
                text = text.upper()
            lines = _wrap(text, width)
            raw = "\n".join(lines)
            self.wraps[block] = (key, text, lines, raw)
        else:
            _, text, lines, raw = cached
        hidden = max(0, len(lines) - limit)
        if hidden:
            self.clipped.add(block)
        else:
            self.clipped.discard(block)
        shown = _show(lines, width, align, hidden, marker)
        preview = raw if not hidden and align == "left" else "\n".join(shown)
        result = [text, width, raw, len(lines), hidden, preview, len(shown) * scale]
        result.extend(shown[:4])
        result.extend([None] * (4 - len(shown)))
        base = _STYLES + _QUESTIONS * block
        self.answers[base:base + _QUESTIONS] = result
        self.dirty.remove(block)

    def apply(self, edits, requests):
        for pos, value in edits.items():
            self._change(pos, value)
        if not requests:
            return ()
        if len(requests) == 1:
            q = requests[0]
            block = self.owner[q]
            if block in self.dirty:
                self._refresh(block)
            return (self.answers[q],)
        take = itemgetter(*requests)
        if self.dirty:
            for block in self.dirty.intersection(take(self.owner)):
                self._refresh(block)
        return take(self.answers)


def special(initial, count, compute):
    return _Preview(initial, count)


_TITLES = ("Paper boats", "A café at dusk", "The summer glasshouse", "Indigo and ochre",
           "Letters from the coast", "Light on the river", "A folded map", "Pale façades")
_NOTES = (
    "An early proof shows the narrow strip of sky later removed from the final print.",
    "Look for the pencil outline beneath the layers of blue ink and transparent wash.",
    "The artist cut two stencils for this scene and printed each colour separately.",
    "The original sketch and a second impression are displayed together for comparison.",
    "A warm grey border separates the woodcut from the lettering below it.",
)


def _screen(start, focus):
    requests = []
    for block in range(start, start + 12):
        base = _STYLES + _QUESTIONS * block
        requests.extend(base + k for k in (6, 4, 7, 8, 9, 10))
    base = _STYLES + _QUESTIONS * focus
    requests.extend(base + k for k in (1, 3, 5, 6))
    return tuple(requests)


def cases(seed: int) -> dict[str, tuple]:
    rng = Random(seed)
    data = [52]
    # Inset, scale, uppercase, alignment, visible line limit, overflow marker.
    for style in ((2, 1, 0, "left", 4, "…"), (1, 2, 1, "center", 2, "…"),
                  (3, 1, 0, "center", 3, " …"), (1, 1, 0, "right", 1, "…"),
                  (4, 1, 1, "left", 3, " →"), (3, 1, 0, "left", 4, "…")):
        data.extend(style)
    for _ in range(68):
        title, note = rng.choice(_TITLES), rng.choice(_NOTES)
        text = rng.choice((title, note, title + ". " + note))
        data.extend((text, rng.choice((0, 0, 1, 2, 3, 4)), rng.choice((None, None, None, 32))))
    for i, note in enumerate(("Map key", "Materials", "Index", "Colophon")):
        data.extend((note, 5, 24 if i == 0 else None))

    frames = []
    for start in (0, 4, 8, 14, 20, 28, 36, 40, 46, 52, 56):
        focus = start + rng.randrange(12)
        view = _screen(start, focus)
        row = _FIRST + 3 * focus
        draft = rng.choice(_TITLES) + " — " + rng.choice(_NOTES)
        style = rng.randrange(5)
        for edits in ({}, {row: draft[:-5]}, {row: draft},
                      {row + 2: rng.randint(18, 36)}, {row + 1: style}, {row + 2: None},
                      {1 + 6 * style + 3: rng.choice(("center", "right", "left"))},
                      {0: rng.choice((40, 48, 56, 64))}):
            frames.append((edits, view))

    # Footnotes first enter the viewport near the end. Their short text fits.
    view = _screen(60, 68)
    row, style = _FIRST + 3 * 68, 1 + 6 * 5
    frames.extend([
        ({}, view), ({style + 5: " [more]"}, view), ({style: 5}, ()),
        ({style + 4: 1}, view), ({row: _NOTES[0]}, view),
        ({style + 5: " →"}, ()), ({}, view),
        ({style + 1: 2}, view), ({}, (5,)), ({row + 2: None}, view),
        ({row + 1: 0}, view), ({style + 5: " †"}, ()), ({row + 1: 5}, view),
        ({style + 2: 1}, view),
    ])
    count = _STYLES + _QUESTIONS * _BLOCKS
    return {"catalogue-line-preview": (tuple(data), count, _compute, frames)}
