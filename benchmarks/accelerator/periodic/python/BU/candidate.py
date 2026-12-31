"""Exact jumps through a short repeating schedule of affine updates."""

from itertools import cycle, islice
from math import comb
from operator import mul, sub


def _direct(state, steps):
    for step in steps:
        # map stops after the last field of state, before the offset.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _scalar(x, schedule, ticks):
    turns, tail = divmod(ticks, len(schedule))
    a, b = 1, 0
    for step in schedule:
        k, c = step[0]
        a, b = k * a, k * b + c
    if a == 1:
        x += turns * b
    elif a == 0:
        x = b
    elif a == -1:
        if turns & 1:
            x = b - x
    else:
        p = pow(a, turns)
        x = p * x + b * ((p - 1) // (a - 1))
    for step in schedule[:tail]:
        k, c = step[0]
        x = k * x + c
    return (x,)


def _sparse(step):
    return tuple((tuple((j, k) for j, k in enumerate(row[:-1]) if k), row[-1])
                 for row in step)


def _apply(transform, state):
    result = []
    for terms, bias in transform:
        for j, weight in terms:
            bias += state[j] * weight
        result.append(bias)
    return tuple(result)


def _compose(after, before):
    """Substitute the earlier rows into the later ones, preserving offsets."""
    result = []
    size = len(before)
    for terms, bias in after:
        if not terms:
            result.append((terms, bias))
        elif len(terms) == 1:
            index, scale = terms[0]
            row, offset = before[index]
            if scale == 1:
                result.append((row, bias + offset) if bias else before[index])
            else:
                result.append((tuple((j, scale * k) for j, k in row), bias + scale * offset))
        else:
            weights = [0] * size
            for index, scale in terms:
                row, offset = before[index]
                bias += scale * offset
                for j, k in row:
                    weights[j] += scale * k
            result.append((tuple((j, k) for j, k in enumerate(weights) if k), bias))
    return tuple(result)


def _fold(schedule, head, tail):
    """Compose full runs, saving already built maps for both partial runs."""
    total = None
    opening = []
    ending = []
    i = 0
    while i < len(schedule):
        base = schedule[i]
        j = i + 1
        while j < len(schedule) and schedule[j] == base:
            j += 1
        # After rotation, the removed opening belongs to the last run.
        # A partial period uses all complete runs before its stopping point.
        first = head if j == len(schedule) else 0
        last = 0
        if i <= tail < j:
            if i:
                ending.append(total)
            last = tail - i
        copies = j - i
        step = _sparse(base)
        while copies:
            if first & 1:
                opening.append(step)
            if last & 1:
                ending.append(step)
            if copies & 1:
                total = step if total is None else _compose(step, total)
            copies >>= 1
            if copies:
                first >>= 1
                last >>= 1
                step = _compose(step, step)
        i = j
    return total, opening, ending


def _jump(transform, state, turns):
    if turns <= 4:
        for _ in range(turns):
            state = _apply(transform, state)
        return state

    # For F(x) = Ax + b, every positive-order forward difference evolves
    # by A alone. Equal second differences imply equal future differences.
    points = [state]
    seen = {}
    last = None
    for i in range(min(turns, len(state) + 3)):
        nxt = _apply(transform, points[-1])
        if nxt == points[-1] or i + 1 == turns:
            return nxt
        delta = tuple(map(sub, nxt, points[-1]))
        if last is not None:
            if delta == last:
                left = turns - i
                return tuple(x + left * v for x, v in zip(points[-1], delta))
            acceleration = tuple(map(sub, delta, last))
            j = i - 1
            start = seen.get(acceleration)
            if start is not None:
                width = j - start
                q, r = divmod(turns - start, width)
                # Over one block the displacement gains the same vector g
                # for each tick by which the starting point is shifted.
                weight = q * r + width * q * (q - 1) // 2
                return tuple(
                    base + q * (later - earlier) + weight * (v - (following - earlier))
                    for base, later, earlier, v, following in
                    zip(points[start + r], points[j], points[start], last, points[start + 1])
                )
            seen[acceleration] = j
        points.append(nxt)
        last = delta

    left = turns - len(points) + 1
    state = points[-1]
    if left > 16:
        # The recorded second differences are distinct, in insertion order.
        # A vanishing higher difference proves a finite Newton expansion.
        layer = list(seen)
        coefficients = [points[0], tuple(map(sub, points[1], points[0]))]
        while len(layer) > 1:
            coefficients.append(layer[0])
            layer = [tuple(map(sub, b, a)) for a, b in zip(layer, layer[1:])]
            if not any(layer[0]):
                weights = tuple(comb(turns, k) for k in range(len(coefficients)))
                return tuple(sum(map(mul, col, weights)) for col in zip(*coefficients))

    # No extrapolation is required for the general case.
    while left:
        if left & 1:
            state = _apply(transform, state)
        left >>= 1
        if left:
            transform = _compose(transform, transform)
    return state


def advance(state, schedule, ticks):
    if not ticks:
        return state
    if ticks <= len(schedule):
        return _direct(state, schedule[:ticks])
    if len(state) == 1:
        return _scalar(state[0], schedule, ticks)
    if ticks <= 4:
        return _direct(state, islice(cycle(schedule), ticks))

    # Drop repetitions of a shorter word before choosing a phase.
    size = len(schedule)
    for width in range(1, size // 2 + 1):
        if schedule[width] == schedule[0] and schedule[:width] * (size // width) == schedule:
            schedule = schedule[:width]
            break
    if len(schedule) == 1:
        return _jump(_sparse(schedule[0]), state, ticks)
    if ticks <= 2 * len(schedule):
        return _direct(state, islice(cycle(schedule), ticks))

    # Rotate to a run boundary but still execute the original opening first.
    # This does not require an inverse, even when some fields are reset.
    shift = 0
    if schedule[0] == schedule[-1]:
        shift = 1
        while schedule[shift] == schedule[0]:
            shift += 1
        schedule = schedule[shift:] + schedule[:shift]
        ticks -= shift

    turns, tail = divmod(ticks, len(schedule))
    period, opening, ending = _fold(schedule, shift, tail)
    for transform in opening:
        state = _apply(transform, state)
    state = _jump(period, state, turns)
    for transform in ending:
        state = _apply(transform, state)
    return state
