"""Repair using consumer inputs, with prefix sums for certified busy queues."""

from itertools import accumulate


def _stock(previous, delta):
    value = previous + delta
    return previous if value < 0 else value


def _blend(pixel, brush):
    color, opacity = brush
    if opacity == 255:
        return color
    back = 255 - opacity
    # Red and blue are separate 16-bit lanes. Round each product sum / 255.
    mask = 0xff00ff
    rb = (pixel & mask) * back + (color & mask) * opacity + 0x800080
    rb += (rb >> 8) & mask
    green = (((pixel >> 8) & 255) * back + ((color >> 8) & 255) * opacity + 127) // 255
    return ((rb >> 8) & mask) | (green << 8)


def _schedule(previous, task):
    release, duration = task
    return (release if release > previous else previous) + duration


def _repair(initial, tape, edits, step, history):
    final = list(initial)
    ids = bytearray()
    before, emitted = [], []
    for slot, arg in tape:
        old = final[slot]
        ids.append(slot)
        before.append(old)
        value = step(old, arg)
        final[slot] = value
        emitted.append(value)
    history.append((tuple(emitted), tuple(final)))

    # Keep the old positions until every affected suffix has been repaired.
    find = ids.find
    carry = [None] * len(initial)
    successor = [0] * len(initial)
    for pos, remove, put in edits:
        stop = pos + remove
        active = []
        for k in range(stop - 1, pos - 1, -1):
            slot = ids[k]
            if carry[slot] is None:
                active.append(slot)
                successor[slot] = find(slot, stop)
            carry[slot] = before[k]

        new_ids, inputs, outputs = bytearray(), [], []
        for slot, arg in put:
            old = carry[slot]
            if old is None:
                # No removed event on this slot. Its next consumer knows
                # the boundary value even if the predecessor is far away.
                active.append(slot)
                nxt = successor[slot] = find(slot, stop)
                old = before[nxt] if nxt >= 0 else final[slot]
            value = step(old, arg)
            new_ids.append(slot)
            inputs.append(old)
            outputs.append(value)
            carry[slot] = value

        for slot in active:
            value, carry[slot] = carry[slot], None
            nxt = successor[slot]
            if nxt >= 0 and before[nxt] == value:
                continue
            while nxt >= 0:
                before[nxt] = value
                value = step(value, tape[nxt][1])
                if value == emitted[nxt]:
                    break
                emitted[nxt] = value
                nxt = find(slot, nxt + 1)
            else:
                final[slot] = value

        ids[pos:stop] = new_ids
        tape[pos:stop] = put
        before[pos:stop] = inputs
        emitted[pos:stop] = outputs
        history.append((tuple(emitted), tuple(final)))
    return tuple(history)


def _serial(initial, tape, edits):
    start = initial[0]
    durations = []
    for i, (_, (release, duration)) in enumerate(tape):
        if duration < 1 or release > start + i:
            return _repair(initial, tape, edits, _schedule, [])
        durations.append(duration)

    # Each task consumes at least one tick. If release[i] <= start+i,
    # the running sum can never wait for a release.
    history = []
    stream = iter(edits)
    while True:
        times = tuple(accumulate(durations, initial=start))
        history.append((times[1:], (times[-1],)))
        edit = next(stream, None)
        if edit is None:
            return tuple(history)
        pos, remove, put = edit
        stop = pos + remove
        shifts_left = len(put) < remove and stop < len(tape)
        tape[pos:stop] = put
        if shifts_left:
            return _repair(initial, tape, stream, _schedule, history)
        added = []
        for i, (_, (release, duration)) in enumerate(put, pos):
            if duration < 1 or release > start + i:
                return _repair(initial, tape, stream, _schedule, history)
            added.append(duration)
        durations[pos:stop] = added


def competitor(payload):
    kind, initial, source, edits = payload
    tape = list(source)
    if kind == "schedule":
        if len(initial) == 1:
            return _serial(initial, tape, edits)
        step = _schedule
    elif kind == "stock":
        step = _stock
    elif kind == "paint":
        step = _blend
    else:
        raise ValueError(kind)
    return _repair(initial, tape, edits, step, [])
