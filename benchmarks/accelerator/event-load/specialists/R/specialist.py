"""Crew demand durations from consecutive daily ferry rosters."""


def _profile(horizon, events, days):
    n = len(events)
    durations = {}
    last = first = 0
    for day in range(1, days + 1):
        limit = day * n // days
        changes = {}
        get = changes.get
        end = leaving = 0
        for a, b, crew in events[first:limit]:
            if a == b:
                continue
            # Hold the previous end until we see the next start. Unloading
            # often hands straight over to boarding with the same staffing.
            if a == end:
                jump = crew - leaving
                if jump:
                    changes[a] = get(a, 0) + jump
            else:
                if leaving:
                    changes[end] = get(end, 0) - leaving
                changes[a] = get(a, 0) + crew
            end, leaving = b, crew
        if leaving:
            changes[end] = get(end, 0) - leaving
        first = limit

        times = sorted(changes)
        if times and times[0] < last:
            return None
        # The previous batch's net change is zero. The gap before this
        # batch, if any, contributes to the same zero level as cancellations.
        level = 0
        for time in times:
            jump = changes[time]
            if jump:
                durations[level] = durations.get(level, 0) + (time - last)
                level += jump
                last = time

    durations[0] = durations.get(0, 0) + (horizon - last)
    return tuple(sorted((level, width) for level, width in durations.items() if width))


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    # The timetable apportions the records evenly with at most 144 per day.
    days = (len(events) + 143) // 144
    answer = _profile(horizon, events, days)
    if answer is None:
        # If day boundaries were lost, restart with a single sorted timeline.
        return _profile(horizon, events, 1)
    return answer
