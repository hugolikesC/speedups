"""Animation previews of a pin driving a bar through a slot with free play."""

from itertools import chain
from random import Random


def label():
    return ("Storyboard frames of a drive pin moving a slotted bar",
            "Frame-by-frame inspection of small reversals in a loose linkage")


def _move(trace, start, finish, frames):
    # Cubic easing between two keyframes, rounded to the nearest track cell.
    scale = frames ** 3
    for i in range(1, frames + 1):
        weight = i * i * (3 * frames - 2 * i)
        trace.append(start + ((finish - start) * weight + scale // 2) // scale)


def _clip(draw, fine):
    def choose(low, high):
        return low + int(draw() * (high - low + 1))

    home = choose(40, 55)
    width = choose(30, 42) if fine else choose(9, 19)
    half = choose(5, 6)
    pin = home
    trace = bytearray()
    panels = []
    if fine:
        # Jog to successive alignment marks, then retrace the marks.
        travel = choose(90, 120)
        marks = [home + i * travel // half for i in range(half + 1)]
        stops = marks[1:] + marks[-2::-1]
    else:
        stops = [choose(26, 65) for _ in range(2 * half)]

    for stop in stops:
        if fine:
            # Move beyond the mark and back off slightly before stopping.
            peak = stop + (1 if stop > pin else -1) * choose(4, 9)
        else:
            peak = choose(188, 241)
        outward, pause, inward = choose(91, 132), choose(5, 22), choose(73, 116)
        start = len(trace)
        _move(trace, pin, peak, outward)
        arrival = len(trace)
        trace.extend(bytes((peak,)) * pause)
        departure = len(trace)
        _move(trace, peak, stop, inward)
        pin = stop

        if fine:
            # Inspect every frame around the reversal and the final alignment.
            points = tuple(range(arrival - choose(18, 30), departure + choose(20, 36)))
            points += (len(trace),)
        else:
            # Adjacent panels share a boundary pose.
            points = (start, start + outward // 2, arrival,
                      departure + inward // 2, len(trace))
        panels.append(points[::-1] if draw() < 0.25 else points)

    # An editor can request the panels in a different order from their recording.
    ordered = tuple(points for _, points in sorted((draw(), p) for p in panels))
    return "viewport", home - width // 2, width, bytes(trace), ordered


def cases(seed):
    draw = Random(seed).random
    return {"ordinary": _clip(draw, False), "adverse": _clip(draw, True)}


def special(payload):
    """Recover slot bounds from the most recent constraints in each gap."""
    kind, left, width, trace, panels = payload
    if kind != "viewport":
        raise ValueError("expected a slot trajectory")
    if width == 256:
        return tuple(((0, 256),) * len(points) for points in panels)

    snapshots = {}
    span = width - 1
    previous = 0
    for end in sorted(set(chain.from_iterable(panels))):
        if end == previous + 1:
            pin = trace[previous]
            if pin < left:
                left = pin
            elif pin > left + span:
                left = pin - span
        elif end > previous:
            # The processed suffix clamps its incoming left edge to [lo, hi].
            lo, hi = 0, 255 - span
            for i in range(end - 1, previous - 1, -1):
                pin = trace[i]
                if pin < hi:
                    if pin <= lo:
                        left = lo
                        break
                    hi = pin
                lower = pin - span
                if lower > lo:
                    if lower >= hi:
                        left = hi
                        break
                    lo = lower
            else:
                left = min(hi, max(lo, left))
        snapshots[end] = left, left + width
        previous = end
    get = snapshots.__getitem__
    return tuple(tuple(map(get, points)) for points in panels)
