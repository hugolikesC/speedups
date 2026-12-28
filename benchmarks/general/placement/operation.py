"""Validate dynamic first-fit inputs and reconstruct every frame independently."""
from hashlib import sha256

MAXIMUM = 2**31 - 1
LIMIT = 1 << 20


class ContractError(ValueError):
    """A fixed diagnostic for a rejected input or record."""


def need(condition, message):
    if not condition:
        raise ContractError(message)


def number(x, low=0, high=MAXIMUM):
    return type(x) is int and low <= x <= high


def literal(value):
    raw = ascii(value).encode("ascii")
    need(len(raw) <= LIMIT, "literal size")
    return sha256(raw).hexdigest(), len(raw)


def validate(payload):
    need(type(payload) is tuple and len(payload) == 4, "input tuple")
    tag, cells, rows, edits = payload
    need(type(tag) is str and tag == "booking", "operation")
    need(type(cells) is tuple and 8 <= len(cells) <= 4096 and all(map(number, cells)), "cells")
    need(type(rows) is tuple and 4 <= len(rows) <= 192, "rows")
    need(type(edits) is tuple and 4 <= len(edits) <= 192, "edits")
    total = 0
    for row in rows:
        need(type(row) is tuple and len(row) == 4, "row tuple")
        a, b, height, width = row
        need(number(a) and number(b, a, len(cells)) and number(height, 1)
             and number(width, 1), "row value")
        total += b - a
    need(total * (len(edits)+1) <= 2_000_000, "span budget")
    for edit in edits:
        need(type(edit) is tuple and len(edit) == 2 and number(edit[0], 0, len(cells)-1)
             and number(edit[1]), "edit")
    return literal(payload)


def locate(cells, row):
    """Search a fresh Boolean byte string. Build no index across requests or edits."""
    left, stop, needed, width = row
    if width > stop - left:
        return None
    mask = bytes(x >= needed for x in cells[left:stop])
    offset = mask.find(b"\1" * width)
    return left+offset if offset >= 0 else None


def oracle(payload):
    _, initial, rows, edits = payload
    cells = list(initial)
    frame = tuple(locate(cells, row) for row in rows)
    frames = [frame]
    effective = overlaps = crossings = searches = changed = active = 0
    for slot, new in edits:
        old = cells[slot]
        if old != new:
            effective += 1
            for (a, b, height, width), best in zip(rows, frame):
                if width > b-a or not a <= slot < b:
                    continue
                overlaps += 1
                if old < height <= new:
                    crossings += 1
                    searches += best is None or slot < best
                elif new < height <= old:
                    crossings += 1
                    searches += best is not None and best <= slot < best+width
        cells[slot] = new
        next_frame = tuple(locate(cells, row) for row in rows)
        changed += sum(x != y for x, y in zip(frame, next_frame))
        active += frame != next_frame
        frame = next_frame
        frames.append(frame)
    need(changed <= searches <= crossings <= overlaps <= effective * len(rows),
         "first-fit accounting")
    answer = tuple(frames), tuple(cells)
    metrics = dict(cells=len(cells), rows=len(rows), edits=len(edits),
                   thresholds=len({r[2] for r in rows}), lengths=len({r[3] for r in rows}),
                   effective=effective, overlaps=overlaps, crossings=crossings, searches=searches,
                   changes=changed, changed_frames=active)
    return answer, metrics


def failure(result, expected):
    """First differing frame or cell. Type tests precede equality including bool versus int."""
    if type(result) is not tuple or len(result) != 2:
        return "result-shape"
    frames, final = result
    wanted, cells = expected
    if type(frames) is not tuple or len(frames) != len(wanted):
        return "frame-count"
    if type(final) is not tuple or len(final) != len(cells):
        return "cell-count"
    for i, (have, want) in enumerate(zip(final, cells)):
        if type(have) is not int or have != want:
            return f"final-{i}"
    seen = set()
    for index, (have, want) in enumerate(zip(frames, wanted)):
        if type(have) is not tuple or len(have) != len(want):
            return f"shape-{index}"
        # A saved tuple may occur many times. Validate its types once but its
        # complete contents at every position, including no-op replacements.
        if id(have) not in seen:
            if not all(v is None or type(v) is int for v in have):
                return f"type-{index}"
            seen.add(id(have))
        if have != want:
            j = next(i for i, (x, y) in enumerate(zip(have, want)) if x != y)
            return f"mismatch-{index}-{j}"
    return None


def copy_input(x, memo):
    """Rebuild tuples while preserving explicit sharing. Scalars are immutable."""
    if type(x) is not tuple:
        return x
    key = id(x)
    if key not in memo:
        memo[key] = tuple(copy_input(v, memo) for v in x)
    return memo[key]
