"""Restore the final zoom of independently recorded map tours."""

from random import Random


def label():
    return (
        "Restore atlas zoom after scroll gestures and overview commands",
        "Restore atlas zoom on local tours staying within nearby scales",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def scrolling():
        start = pick(13)
        events = bytearray()
        for _ in range(90 + pick(41)):
            if pick(24) == 0:
                events.append(0)
            else:
                # One gesture sends several ticks at the same speed.
                tick = 1 + pick(6)
                events.extend((tick,) * (1 + pick(5)))
        return start, bytes(events)

    def local():
        # The tour editor chooses successive zoom targets from levels 3 to 9.
        start = level = 3 + pick(7)
        events = bytearray()
        for _ in range(170 + pick(61)):
            target = 3 + pick(6)
            if target >= level:
                target += 1
            while level != target:
                distance = min(1 + pick(3), abs(target - level))
                if target > level:
                    events.append(distance)
                    level += distance
                else:
                    events.append(3 + distance)
                    level -= distance
        return start, bytes(events)

    return {
        "ordinary": ("stock", tuple(scrolling() for _ in range(8))),
        "adverse": ("stock", tuple(local() for _ in range(8))),
    }


def _other(kind, histories):
    # Compatibility with the remaining finite-state operations.
    out = []
    for state, events in histories:
        last = events.rfind(0)
        if last >= 0:
            state = 0
        if kind == "sensor":
            for event in events[last + 1:]:
                state = (state * 3 + 1 + event) // 4
        elif kind == "wrap":
            for event in events[last + 1:]:
                joined = state + event + 1
                state = joined if state and joined <= 24 else event
        else:
            raise ValueError("unknown operation")
        out.append(state)
    return tuple(out)


def special(payload):
    """Compose bounded shifts in reverse, then resolve any remaining prefix."""
    kind, histories = payload
    if kind != "stock":
        return _other(kind, histories)
    table = None
    answers = []
    for start, events in histories:
        # The suffix maps z to clamp(z + shift, low, high).
        low = shift = 0
        high = 12
        cut = max(0, len(events) - 32)
        for event in reversed(events[cut:]):
            if event == 0:
                answers.append(low)
                break
            if event <= 3:
                shift += event
                if shift >= high:
                    answers.append(high)
                    break
                if shift > low:
                    low = shift
            else:
                shift -= event - 3
                top = 12 + shift
                if top <= low:
                    answers.append(low)
                    break
                if top < high:
                    high = top
        else:
            state = start
            if cut:
                reset = events.rfind(0, 0, cut)
                if reset >= 0:
                    state = 0
                if table is None:
                    # Sliding 13-byte slices encode a move with clamped ends.
                    pad = bytes(3) + bytes(range(13)) + bytes((12,)) * 3
                    table = (bytes(13),) + tuple(
                        pad[3 + d:16 + d] for d in (1, 2, 3, -1, -2, -3)
                    )
                for event in events[reset + 1:cut]:
                    state = table[event][state]
            answers.append(min(high, max(low, state + shift)))
    return tuple(answers)
