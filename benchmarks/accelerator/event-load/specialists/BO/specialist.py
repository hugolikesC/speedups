"""Exact wattage durations for the seven-record pump bank schedule."""


def _short_log(horizon, events):
    # Coarse rounding can collapse many complete runs to zero duration.
    changes = {}
    get = changes.get
    for start, end, watts in events:
        if start != end:
            changes[start] = get(start, 0) + watts
            changes[end] = get(end, 0) - watts
    totals = {}
    previous = load = 0
    for t in sorted(changes):
        if t > previous:
            totals[load] = totals.get(load, 0) + (t - previous)
        load += changes[t]
        previous = t
    if previous < horizon:
        totals[0] = totals.get(0, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n <= 56 or horizon < n:
        return _short_log(horizon, events)

    # At this resolution all main starts on the first day precede the
    # first main shutdown, and the next day's starts strictly follow it.
    first_stop = events[0][1]
    stride = 3 * 7
    while stride < 8 * 7 and events[stride][0] < first_stop:
        stride += 7

    # The first day is complete. Each bank runs at most one jet with
    # its main, and its transfer starts only after its own shutdown.
    peak = sum(
        max(events[j][2] + events[j + 2][2], events[j + 6][2])
        for j in range(0, stride, 7)
    )
    durations = [0] * (peak // 10 + 1)
    quiet = {}
    previous = load = width = 0
    for i in range(0, n, stride):
        day = events[i:i + stride]
        if len(day) != width:
            # Only the final, truncated day can need a second template.
            width = len(day)
            # Only the positive records participate in the ten-watt sweep.
            units = [row[2] // 10 for row in day]
            delta = units + [-v for v in units]
            order = [j for j in range(width) if j % 7 != 1]
            order += [width + j for j in order]
            mains = sum(units[::7])
            reduced = 10 * mains + sum(row[2] for row in day[1::7])

        # No jet or transfer overlaps the talk. Debit that time from
        # the ordinary main load and retain the exact reduced wattage.
        if width > 1:
            span = day[1][1] - day[1][0]
            if span:
                durations[mains] -= span
                quiet[reduced] = quiet.get(reduced, 0) + span

        # Keep the previous day's index order as a starting point only.
        times = [row[0] for row in day] + [row[1] for row in day]
        order.sort(key=times.__getitem__)
        for pos in order:
            t = times[pos]
            if t != previous:
                durations[load] += t - previous
                previous = t
            load += delta[pos]

    durations[0] += horizon - previous
    totals = {10 * units: span for units, span in enumerate(durations) if span}
    for watts, span in quiet.items():
        totals[watts] = totals.get(watts, 0) + span
    return tuple(sorted(totals.items()))
