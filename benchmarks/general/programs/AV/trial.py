"""Prefix queries on an edited sequence, with exact reuse after convergence."""

from functools import reduce
from itertools import accumulate
from random import Random


def _press(state, job):
    release, printing, binding = job
    printed = max(state[0], release) + printing
    return printed, max(state[1], printed) + binding


def _wrap(state, width):
    line, column = state
    if not width:
        return line + 1, 0
    end = column + width + (column > 0)
    return (line, end) if end <= 40 else (line + 1, width)


def _blend(state, dab):
    r, g, b = state
    x, y, z, a = dab
    t = 255 - a
    return ((r * t + x * a + 127) // 255,
            (g * t + y * a + 127) // 255,
            (b * t + z * a + 127) // 255)


def _job(payload):
    tag, initial, events = payload
    if tag == "press":
        return initial, events, (0, 0), _press
    if tag == "wrap":
        return initial, events, (0, 0), _wrap
    if tag == "blend":
        return initial, events, (255, 255, 255), _blend
    raise ValueError("unknown operation")


def _direct(initial, events, start, step):
    data = list(initial)
    n = len(data)
    out = []
    for event in events:
        if type(event) is int:
            out.append(reduce(step, data if event == n else data[:event], start))
        else:
            i, data_item = event
            data[i] = data_item
    return tuple(out)


def _prefix(initial, events, start, step):
    data = list(initial)
    states = [start] * (len(data) + 1)
    valid = 0
    out = []
    for event in events:
        if type(event) is int:
            k = event
            if k > valid:
                states[valid:k + 1] = accumulate(data[valid:k], step, initial=states[valid])
                valid = k
            out.append(states[k])
        else:
            i, value = event
            if value != data[i]:
                data[i] = value
                if i < valid:
                    valid = i
    return tuple(out)


def _repair(initial, events, start, step):
    data = list(initial)
    states = [start] * (len(data) + 1)
    high = pending = 0
    out = []
    for event in events:
        if type(event) is not int:
            i, value = event
            if value != data[i]:
                data[i] = value
                if i < high:
                    pending |= 1 << i
            continue

        k = event
        while pending:
            i = (pending & -pending).bit_length() - 1
            if i >= k:
                break
            # Repair a contiguous run. Only inspect the mask at a run boundary.
            stop = min(high, k, i + 12)
            state = states[i]
            for j in range(i, stop):
                state = step(state, data[j])
                if state == states[j + 1]:
                    pending &= -(2 << j)  # keep later, independent edits
                    break
                states[j + 1] = state
            else:
                if stop < k or stop == high:
                    # Exhausted the repair budget or reached the cached end.
                    high, pending = stop, 0
                else:
                    # The read ended mid-run. The next edge must be revisited.
                    pending = ((pending >> stop) | 1) << stop
                break

        if k > high:
            states[high:k + 1] = accumulate(data[high:k], step, initial=states[high])
            high = k
        out.append(states[k])
    return tuple(out)


def direct(payload):
    return _direct(*_job(payload))


def strong(payload):
    return _prefix(*_job(payload))


def optimized(payload):
    return _repair(*_job(payload))


def label():
    return ("Print and bind completion times after job edits",
            "Text cursor positions after changing word widths",
            "Pixel color after editing translucent brush strokes",
            "Completion times in an overloaded print shop")


def _queue(tag, initial, draw, change, rounds):
    n = len(initial)
    events = [n]
    for r in range(rounds):
        edit = change()
        events.append(edit)
        if r % 5 == 4:
            events.append(change())
        events.append(edit[0] + 1 if r % 2 == 0 else draw(n + 1))
        events.append(n)
    return tag, initial, tuple(events)


def _print_job(draw, gap, editable):
    jobs = []
    release = 0
    for _ in range(104):
        release += draw(gap)
        jobs.append((release, 2 + draw(5), 2 + draw(5)))

    def change():
        i = draw(editable)
        release, duration, binding = jobs[i]
        return i, (release, duration + 1 + draw(4), binding)

    return _queue("press", tuple(jobs), draw, change, 19)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def dab():
        return draw(256), draw(256), draw(256), 40 + draw(185)

    press = _print_job(draw, 14, 104)
    words = tuple(1 + draw(11) if draw(14) else 0 for _ in range(112))

    def retouch():
        i = draw(len(words))
        return i, max(1, words[i] + draw(5) - 2)

    text = _queue("wrap", words, draw, retouch, 19)
    paint = _queue("blend", tuple(dab() for _ in range(80)), draw,
                   lambda: (draw(80), dab()), 16)
    busy = _print_job(draw, 2, 24)
    return {"first": press, "second": text, "third": paint, "adverse": busy}
