"""Power duration histograms for nested soundstage lighting cues."""

from collections import defaultdict


def _sweep(horizon, events):
    """Combine changes on the same minute when stages share a time slot."""
    if horizon <= min(4096, 2 * len(events)):
        # Only a small, input-bounded table of endpoint changes.
        diff = [0] * (horizon + 1)
        for a, b, watts in events:
            diff[a] += watts
            diff[b] -= watts
        changes = ((t, d) for t, d in enumerate(diff) if d)
    else:
        diff = defaultdict(int)
        for a, b, watts in events:
            diff[a] += watts
            diff[b] -= watts
        changes = sorted(diff.items())

    durations = defaultdict(int)
    level = previous = 0
    for t, change in changes:
        if t > previous:
            durations[level] += t - previous
            previous = t
        level += change
    if previous < horizon:
        durations[level] += horizon - previous
    return tuple(sorted(durations.items()))


def _effects(durations, start, stop, level, changes):
    """Accumulate one take containing several independently switched effects."""
    changes.sort()
    for t, change in changes:
        if t > start:
            durations[level] += t - start
            start = t
        level += change
    if start < stop:
        durations[level] += stop - start


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if n < 3 or horizon < 30 * ((n + 4) // 16):
        # Every setup except the last has at least 16 cues. A trailing
        # setup in a multi-setup batch has at least 12. Short timelines
        # can therefore reuse a time slot on a parallel stage.
        return _sweep(horizon, events)

    durations = defaultdict(int)
    cues = iter(events)
    work = next(cues)
    previous = 0
    idle = horizon
    while work is not None:
        call, wrap, lamps = work
        key = next(cues, None)
        fill = next(cues, None)
        if key is None or fill is None:
            return _sweep(horizon, events)
        focus, cut, key_watts = key
        ready, fill_stop, fill_watts = fill
        if not (previous <= call <= focus <= ready <= cut <= wrap and fill_stop == cut):
            return _sweep(horizon, events)
        previous = wrap
        idle -= wrap - call
        durations[lamps] += (focus - call) + (wrap - cut)
        durations[lamps + key_watts] += ready - focus
        background = lamps + key_watts + fill_watts
        gaps = cut - ready

        cue = next(cues, None)
        while cue is not None and cue[0] < cut:
            a, b, watts = cue
            if a < ready or b > cut:
                return _sweep(horizon, events)
            gaps -= b - a
            level = background + watts
            single = changes = None
            cue = next(cues, None)
            while cue is not None and cue[0] < b:
                x, y, power = cue
                if x == a and y == b:
                    level += power
                elif x < a or y > b:
                    return _sweep(horizon, events)
                elif single is None:
                    single = cue
                else:
                    if changes is None:
                        s, e, p = single
                        changes = [(s, p), (e, -p)]
                    changes.append((x, power))
                    changes.append((y, -power))
                cue = next(cues, None)

            if single is None:
                durations[level] += b - a
            elif changes is None:
                x, y, power = single
                durations[level] += (b - a) - (y - x)
                durations[level + power] += y - x
            else:
                _effects(durations, a, b, level, changes)

        durations[background] += gaps
        work = cue
    if idle:
        durations[0] += idle
    return tuple(sorted((p, dt) for p, dt in durations.items() if dt))
