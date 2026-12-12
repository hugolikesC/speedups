"""Integer scene extents and responsive panel layout with conditional queries."""
from random import Random


def _picker(seed):
    # Use the reproducible Random.random sequence for all small discrete draws.
    rng = Random(seed)

    def pick(low, high):
        return low + int(rng.random() * (high - low + 1))

    return pick


# Canvas question order: selected tabs, widget edges, group edges, canvas
# edges, then width and height for each group and the whole canvas.
_GROUPS = 12
_STRIDE = 45  # Five group fields plus two tabs of four five-field widgets.
_WIDGET = _GROUPS
_GROUP = _WIDGET + 32 * _GROUPS
_BOARD = _GROUP + 4 * _GROUPS
_SIZE = _BOARD + 4
_CANVAS_COUNT = _SIZE + 2 * (_GROUPS + 1)


def _extent(q, read, ask):
    if q < _WIDGET:
        base = _STRIDE * q
        return read(base + 1) if read(base) else None

    if q < _GROUP:
        widget, side = divmod(q - _WIDGET, 4)
        group, local = divmod(widget, 8)
        base = _STRIDE * group
        item = base + 5 + 5 * local
        if side < 2:
            if ask(group) != local // 4 or not read(item):
                return None
            return read(base + 2 + side) + read(item + 1 + side)
        start = ask(q - 2)
        return None if start is None else start + read(item + 1 + side)

    if q < _SIZE:
        group, side = divmod(q - _GROUP, 4)
        if group == _GROUPS:
            first, count, pad = _GROUP, _GROUPS, 0
        else:
            tab = ask(group)
            if tab is None:
                return None
            first, count, pad = _WIDGET + 32 * group + 16 * tab, 4, read(_STRIDE * group + 4)
        edges = [ask(first + 4 * i + side) for i in range(count)]
        present = [value for value in edges if value is not None]
        if not present:
            return None
        return min(present) - pad if side < 2 else max(present) + pad

    group, axis = divmod(q - _SIZE, 2)
    low = _GROUP + 4 * group + axis
    start = ask(low)
    return None if start is None else ask(low + 2) - start


def _selection(group, tab, overview):
    # Fit-to-canvas, minimap, selection handles and inspector. Different
    # consumers can ask for the same edge in one paint.
    canvas_width = _SIZE + 2 * _GROUPS
    queries = list(range(_BOARD, _BOARD + 4)) + [canvas_width, canvas_width + 1]
    shown = range(_GROUPS) if overview else (group, (group + 1) % _GROUPS)
    for g in shown:
        queries.extend(range(_GROUP + 4 * g, _GROUP + 4 * g + 4))
    first = _WIDGET + 32 * group + 16 * tab
    queries.extend(range(first, first + 16))
    queries.extend((group, _GROUP + 4 * group, _SIZE + 2 * group, _SIZE + 2 * group + 1))
    return tuple(queries)


def _canvas(pick):
    inputs = []
    for g in range(_GROUPS):
        inputs.extend((1, pick(0, 1), 260 * (g % 4) - 450, 180 * (g // 4) - 250, pick(3, 9)))
        for w in range(8):
            visible = 1 if w % 4 == 0 else pick(0, 1)
            x = 120 * (w % 2) + pick(-5, 5)
            y = 70 * ((w // 2) % 2) + pick(-5, 5)
            inputs.extend((visible, x, y, pick(60, 114), pick(30, 65)))

    frames = []
    for g in range(_GROUPS):
        base = _STRIDE * g
        tab = inputs[base + 1]
        first = base + 5 + 20 * tab
        focus = _selection(g, tab, False)
        other = _selection(g, 1 - tab, False)
        overview = _selection(g, tab, True)
        # Review each group. A background edit can land on an inactive
        # tab, or while the whole group is hidden and no paint is requested.
        frames.extend((
            ({}, overview),
            ({first + 3: inputs[first + 3] + pick(1, 20)}, focus),
            ({first + 15: 1 - inputs[first + 15]}, focus),
            ({base + 1: 1 - tab}, other),
            ({first + 2: inputs[first + 2] + pick(2, 12)}, other),
            ({base: 0}, other),
            ({first + 1: inputs[first + 1] - pick(5, 25)}, ()),
            ({}, other),
            ({base: 1, base + 1: tab}, overview),
            ({base + 2: inputs[base + 2] + pick(-20, 20)}, focus),
        ))
    return tuple(inputs), _CANVAS_COUNT, _extent, frames


# Inspector question order: text capacity, row and panel heights, document
# height, scroll, panel and row tops, clipped row and header heights, hit.
_PANELS = 8
_PER_PANEL = 10
_ROWS = _PANELS * _PER_PANEL
_ROW_HEIGHT = 1
_PANEL_HEIGHT = _ROW_HEIGHT + _ROWS
_DOCUMENT = _PANEL_HEIGHT + _PANELS
_SCROLL = _DOCUMENT + 1
_PANEL_TOP = _SCROLL + 1
_ROW_TOP = _PANEL_TOP + _PANELS
_ROW_CLIP = _ROW_TOP + _ROWS
_HEADER_CLIP = _ROW_CLIP + _ROWS
_HIT = _HEADER_CLIP + _PANELS


def _inspector(q, read, ask):
    if q == 0:
        return max(1, (read(0) - 40) // 8)
    if q < _PANEL_HEIGHT:
        row = q - _ROW_HEIGHT
        item = 5 + _PANELS + 2 * row
        if read(5 + row // _PER_PANEL) != 2 or not read(item):
            return 0
        columns = ask(0)
        return 8 + 16 * ((read(item + 1) + columns - 1) // columns)
    if q < _DOCUMENT:
        panel = q - _PANEL_HEIGHT
        mode = read(5 + panel)
        if mode != 2:
            return 24 if mode else 0
        first = _ROW_HEIGHT + _PER_PANEL * panel
        return 24 + sum(ask(first + i) for i in range(_PER_PANEL))
    if q == _DOCUMENT:
        return sum(ask(_PANEL_HEIGHT + p) for p in range(_PANELS))
    if q == _SCROLL:
        return max(0, min(read(2), ask(_DOCUMENT) - read(1)))
    if q < _ROW_TOP:
        panel = q - _PANEL_TOP
        if not ask(_PANEL_HEIGHT + panel):
            return None
        return sum(ask(_PANEL_HEIGHT + p) for p in range(panel)) - ask(_SCROLL)
    if q < _ROW_CLIP:
        row = q - _ROW_TOP
        if not ask(_ROW_HEIGHT + row):
            return None
        panel = row // _PER_PANEL
        offset = sum(ask(_ROW_HEIGHT + r) for r in range(panel * _PER_PANEL, row))
        return ask(_PANEL_TOP + panel) + 24 + offset
    if q < _HIT:
        header = q >= _HEADER_CLIP
        index = q - (_HEADER_CLIP if header else _ROW_CLIP)
        top = ask((_PANEL_TOP if header else _ROW_TOP) + index)
        if top is None or top >= read(1):
            return 0
        height = 24 if header else ask(_ROW_HEIGHT + index)
        return max(0, min(read(1), top + height) - max(0, top))

    x, y = read(3), read(4)
    if 0 <= x < read(0) and 0 <= y < read(1):
        for panel in range(_PANELS):
            top = ask(_PANEL_TOP + panel)
            if top is None or not top <= y < top + ask(_PANEL_HEIGHT + panel):
                continue
            if y < top + 24:
                return _ROWS + panel
            first = panel * _PER_PANEL
            for row in range(first, first + _PER_PANEL):
                start = ask(_ROW_TOP + row)
                if start is not None and start <= y < start + ask(_ROW_HEIGHT + row):
                    return row
    return None


def _preview(pick):
    # Width, height, scroll request, pointer x/y, panel modes, then
    # (visible, fixed-width character count) for each row.
    inputs = [204, 360, 0, 50, 12, 2, 2, 1, 2, 2, 0, 2, 2]
    for row in range(_ROWS):
        visible = 1 if row % _PER_PANEL == 0 else min(1, pick(0, 5))
        inputs.extend((visible, pick(6, 192)))

    frames = []
    for step in range(100):
        # Repeated splitter drags while scrolling up and down. Many rows
        # share the new wrapping threshold, even off screen.
        width = 204 + 32 * (12 - abs(12 - step % 24))
        height = 360 + 48 * ((step // 12) % 4)
        scroll = 95 * (40 - abs(40 - step % 80))
        edits = {0: width, 1: height, 2: scroll, 3: pick(-5, width + 5), 4: pick(-8, height + 8)}
        panel = (step // 12) % _PANELS
        first = panel * _PER_PANEL
        phase = step % 12
        if phase in (2, 5, 8):
            edits[5 + panel] = {2: 1, 5: 0, 8: 2}[phase]
        elif phase == 6:
            # A background label update while its panel is hidden.
            edits[5 + _PANELS + 2 * first + 1] = pick(12, 180)

        queries = [_HIT, _DOCUMENT, _SCROLL]
        queries.extend(range(_HEADER_CLIP, _HIT))
        if step % 5 == 0:  # All row origins and visible heights.
            queries.extend(range(_ROW_TOP, _HEADER_CLIP))
        elif step % 5 == 4:  # Only the inspected panel needs row clipping.
            queries.extend(range(_ROW_CLIP + first, _ROW_CLIP + first + _PER_PANEL))
        else:
            queries.extend(range(_ROW_CLIP, _HEADER_CLIP))
        queries.extend((_PANEL_TOP + panel, _ROW_TOP + first, _HIT))
        frames.append((edits, tuple(queries)))
    return tuple(inputs), _HIT + 1, _inspector, frames


def cases(seed: int) -> dict[str, tuple]:
    return {"canvas-extent": _canvas(_picker(2 * seed)),
            "inspector-reflow": _preview(_picker(2 * seed + 1))}
