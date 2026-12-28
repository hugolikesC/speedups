"""Repair ordered, interleaved state histories after online splices."""

from random import Random


def _stock(on_hand, change):
    updated = on_hand + change
    return on_hand if updated < 0 else updated


def _paint(rgb, brush):
    color, alpha = brush
    if alpha == 255:
        return color
    left = 255 - alpha
    r = ((rgb >> 16) * left + (color >> 16) * alpha + 127) // 255
    g = (((rgb >> 8) & 255) * left + ((color >> 8) & 255) * alpha + 127) // 255
    b = ((rgb & 255) * left + (color & 255) * alpha + 127) // 255
    return (r << 16) | (g << 8) | b


def _finish(ready, job):
    release, duration = job
    return max(ready, release) + duration


def _kernel(kind):
    if kind == 'stock':
        return _stock
    if kind == 'paint':
        return _paint
    if kind == 'schedule':
        return _finish
    raise ValueError(kind)


def _evaluate(step, initial, events):
    state = list(initial)
    after = []
    for lane, arg in events:
        value = step(state[lane], arg)
        state[lane] = value
        after.append(value)
    return after, state


def direct(payload):
    kind, initial, events, edits = payload
    step = _kernel(kind)
    tape = list(events)
    after, state = _evaluate(step, initial, tape)
    results = [(tuple(after), tuple(state))]
    for pos, remove, insert in edits:
        tape[pos:pos + remove] = insert
        after, state = _evaluate(step, initial, tape)
        results.append((tuple(after), tuple(state)))
    return tuple(results)


def strong(payload):
    """Incremental repair with one backward scan and one forward scan."""
    kind, initial, events, edits = payload
    step = _kernel(kind)
    tape = list(events)
    after, state = _evaluate(step, initial, tape)
    results = [(tuple(after), tuple(state))]
    for pos, remove, insert in edits:
        stop = pos + remove
        need = {lane for lane, _ in tape[pos:stop]}
        need.update(lane for lane, _ in insert)
        active = {}
        for j in range(pos - 1, -1, -1):
            lane = tape[j][0]
            if lane in need:
                active[lane] = after[j]
                need.remove(lane)
                if not need:
                    break
        for lane in need:
            active[lane] = initial[lane]
        tape[pos:stop] = insert
        after[pos:stop] = [None] * len(insert)
        for j in range(pos, len(tape)):
            lane, arg = tape[j]
            if lane in active:
                value = step(active[lane], arg)
                if value == after[j]:
                    del active[lane]
                    if not active:
                        break
                else:
                    after[j] = active[lane] = value
        for lane, value in active.items():
            state[lane] = value
        results.append((tuple(after), tuple(state)))
    return tuple(results)


def optimized(payload):
    """Use an editable byte per event to find only the affected consumers."""
    kind, initial, events, edits = payload
    step = _kernel(kind)
    tape = list(events)
    after, state = _evaluate(step, initial, tape)
    results = [(tuple(after), tuple(state))]
    lanes = bytearray(lane for lane, _ in tape)
    for pos, remove, insert in edits:
        stop = pos + remove
        incoming = bytes(lane for lane, _ in insert)
        changed = set(lanes[pos:stop])
        changed.update(incoming)
        lanes[pos:stop] = incoming
        tape[pos:stop] = insert
        after[pos:stop] = [None] * len(insert)
        for lane in changed:
            prev = lanes.rfind(lane, 0, pos)
            value = initial[lane] if prev < 0 else after[prev]
            j = lanes.find(lane, pos)
            while j >= 0:
                value = step(value, tape[j][1])
                if value == after[j]:
                    break  # Same outgoing state at an aligned, surviving event.
                after[j] = value
                j = lanes.find(lane, j + 1)
            else:
                state[lane] = value
        results.append((tuple(after), tuple(state)))
    return tuple(results)


def label():
    return ('Reconcile inventory receipts and orders by product',
            'Revise a sequence of translucent pixel brush stamps',
            'Reschedule released jobs on independent workstations',
            'Change requests near the front of a backlogged queue')


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def make(kind, initial, argument, busy=False):
        n = 384 + draw(65)
        lanes = len(initial)

        def event(j):
            return draw(lanes), argument(j)

        source = tuple(event(j) for j in range(n))
        edits = []
        for _ in range(36 + draw(9)):
            if busy:
                pos, remove, count = draw(24), 1, 1
            else:
                pos = draw(n - 3)
                remove, count = ((1, 1), (0, 1), (2, 0), (1, 2), (3, 2))[draw(5)]
            insert = tuple(event(pos + j) for j in range(count))
            edits.append((pos, remove, insert))
            n += count - remove
        return kind, initial, source, tuple(edits)

    stock = make('stock', tuple(15 + draw(70) for _ in range(72 + draw(32))),
                 lambda j: (1 + draw(19)) * (-1 if draw(5) else 1))
    paint = make('paint', tuple(draw(1 << 24) for _ in range(88 + draw(36))),
                 lambda j: (draw(1 << 24), (48, 96, 128, 192, 224, 255)[draw(6)]))
    schedule = make('schedule', (0,) * (42 + draw(23)),
                    lambda j: (j * 3 + draw(12), 30 + draw(220)))
    backlog = make('schedule', (draw(30),), lambda j: (j, 5 + draw(50)), True)
    return {'first': stock, 'second': paint, 'third': schedule, 'adverse': backlog}
