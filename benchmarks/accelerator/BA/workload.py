"""Produce ordered hourly sort keys for filtered photo contact sheets."""

from operator import mul
from random import Random


_INTERIOR, _WIDE, _DETAIL, _EVENING = 1, 2, 4, 8
_BRACKET, _RENDER, _PICK, _REJECT = 16, 32, 64, 128
_TIME_MASK = 16383
_WEEK = 7 * 24 * 60
_FIELDS = (
    ("proof_require", "proof_hide", "proof_import", "proof_oldest"),
    ("layout_require", "layout_hide", "layout_import", "layout_oldest"),
    ("finish_require", "finish_hide", "finish_import", "finish_oldest"),
)


def label():
    return "Photo contact sheet filters and hour sorting"


def score(item, read):
    """Return a direction-adjusted minute or -1 for a filtered tile."""
    required, hidden, use_import, oldest = _FIELDS[read("view")]
    tags = item & 255
    need = read(required)
    if tags & need != need or tags & read(hidden):
        return -1
    # Time fields are one-based. A missing capture stamp falls back to
    # import time regardless of the workspace's chosen clock.
    stamp = (item >> 8) & _TIME_MASK
    if not stamp or read(use_import):
        stamp = (item >> 22) & _TIME_MASK
    return _WEEK - stamp if read(oldest) else stamp - 1


def post(value):
    """Zero hides a tile. Visible tiles have hourly keys from 1 to 168."""
    return 0 if value < 0 else 1 + value // 60


def _photos(pick):
    # Six shooting days. Derivatives can arrive on the seventh day.
    days = []
    serial = 0
    for day in range(6):
        shots = []
        for opening in (455, 735, 1020):
            base = day * 1440 + opening + pick(20)
            location = _INTERIOR if pick(2) else 0
            for i in range(42 + pick(16)):
                taken = base + 2 * i + pick(2)
                imported = base + 150 + i // 4
                tags = location | (0, _WIDE, _DETAIL)[pick(3)]
                if taken % 1440 >= 1080:
                    tags |= _EVENING
                if pick(5) == 0:
                    tags |= _BRACKET
                mark = pick(10)
                if mark < 4:
                    tags |= _PICK
                elif mark == 9:
                    tags |= _REJECT
                serial += 1
                shots.append((serial << 36) | ((imported + 1) << 22)
                             | ((taken + 1) << 8) | tags)
                if tags & _PICK and pick(2):
                    # Some rendered copies retain the original camera stamp.
                    rendered = (day + 1) * 1440 + 540 + pick(540)
                    stamp = taken + 1 if pick(3) else 0
                    serial += 1
                    shots.append((serial << 36) | ((rendered + 1) << 22)
                                 | (stamp << 8) | tags | _RENDER)
        days.append(shots)
    return days


def _record(frames, state, items, view, changes):
    requested = (("view", view),) + changes
    delta = tuple((field, value) for field, value in requested if state[field] != value)
    state.update(delta)
    frames.append((delta, tuple(items)))


def _review(pick, initial, days):
    # Each day has a comparison strip. Pinned images also remain in the grid.
    sheets = []
    for shots in days:
        pins = [shots[pick(len(shots))] for _ in range(3)]
        sheets.append(pins + shots)
    state = dict(initial)
    frames = []
    for i, current in enumerate(sheets):
        adjacent = sheets[i - 1]
        _record(frames, state, current, 0, (("proof_require", 0),))
        _record(frames, state, adjacent, 1, (("layout_require", _PICK),))
        _record(frames, state, current, 0, ())
        detail = (_WIDE, _INTERIOR, _DETAIL, _BRACKET)[pick(4)]
        _record(frames, state, current, 0, (("proof_require", detail),))
        _record(frames, state, adjacent, 2, (("finish_oldest", pick(2)),))
        selection = _PICK | (0, 0, _DETAIL, _WIDE)[pick(4)]
        _record(frames, state, adjacent, 1, (("layout_require", selection),))
    return initial, tuple(frames)


def _browse(pick, initial, days):
    # Each workspace has its own scroll position in a filmstrip spanning
    # the whole project. Moving by a few rows leaves overlapping tiles.
    roll = [photo for shots in days for photo in shots]
    limit = len(roll) - 192 + 1
    cursors = [pick(limit) for _ in _FIELDS]
    state = dict(initial)
    frames = []
    for _ in range(12):
        for view, (required, hidden, clock, direction) in enumerate(_FIELDS):
            start = cursors[view]
            width = 120 + 24 * pick(4)
            items = roll[start:start + width]
            cursors[view] = (start + 24 * (1 + pick(3))) % limit
            facet = (0, 0, _INTERIOR, _WIDE, _DETAIL, _EVENING, _BRACKET)[pick(7)]
            need = (0, _PICK, _RENDER)[view] | facet
            omit = _REJECT
            if not facet & _BRACKET and pick(3) == 0:
                omit |= _BRACKET
            changes = ((required, need), (hidden, omit), (clock, pick(2)),
                       (direction, pick(2)))
            _record(frames, state, items, view, changes)
    return initial, tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    initial = (
        ("view", 0),
        ("proof_require", 0), ("proof_hide", _REJECT),
        ("proof_import", 0), ("proof_oldest", 1),
        ("layout_require", _PICK), ("layout_hide", _REJECT),
        ("layout_import", 0), ("layout_oldest", 0),
        ("finish_require", _RENDER), ("finish_hide", _REJECT),
        ("finish_import", 1), ("finish_oldest", 0),
    )
    days = _photos(pick)
    return {"ordinary": _review(pick, initial, days),
            "adverse": _browse(pick, initial, days)}


def _filter_table(need, omit):
    """Entry t is one exactly when tag byte t passes the two masks."""
    if need & omit:
        return bytes(256)
    allowed = b"\x01"
    while len(allowed) < 256:
        bit = len(allowed)
        # The lower half lacks this bit and the upper half has it.
        if need & bit:
            allowed = bytes(bit) + allowed
        elif omit & bit:
            allowed = allowed + bytes(bit)
        else:
            allowed = allowed + allowed
    return allowed


def _hours(items, use_import):
    if use_import:
        return bytes((((p >> 22) & _TIME_MASK) + 59) // 60 for p in items)
    return bytes(((((p >> 8) & _TIME_MASK) or ((p >> 22) & _TIME_MASK)) + 59) // 60
                 for p in items)


def special(payload):
    """Share ordered photo columns and retain rendered variants during this job."""
    initial, frames = payload
    state = dict(initial)
    flip = bytes(1) + bytes(range(168, 0, -1)) + bytes(87)
    sheets = {}
    filters = {}
    answers = []
    for changes, items in frames:
        state.update(changes)
        required, hidden, clock, direction = _FIELDS[state["view"]]
        need, omit = state[required], state[hidden]
        basis, oldest = state[clock], state[direction]
        column = basis + 2 * oldest
        settings = need, omit, column

        sheet = sheets.get(items)
        if sheet is None:
            sheet = bytes(p & 255 for p in items), [None] * 4, {}
            sheets[items] = sheet
        tags, columns, rendered = sheet
        reply = rendered.get(settings)
        if reply is None:
            hours = columns[column]
            if hours is None:
                hours = columns[basis]
                if hours is None:
                    hours = columns[basis] = _hours(items, basis)
                if oldest:
                    hours = columns[column] = hours.translate(flip)

            if need or omit:
                rule = need, omit
                table = filters.get(rule)
                if table is None:
                    table = filters[rule] = _filter_table(need, omit)
                reply = tuple(map(mul, hours, tags.translate(table)))
            else:
                reply = tuple(hours)
            rendered[settings] = reply
        answers.append(reply)
    return tuple(answers)
