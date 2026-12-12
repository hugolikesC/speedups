"""Synthetic one-minute snapshots of a background job dashboard."""

from random import Random


_APPS = ("Amber", "Grün", "藍", "Violet", "🌱")
_LANES = ("uploads", "exports", "previews", "alerts")
_NOTES = ("Draining workers", 'Waiting for "resume"', "Révision\nen cours", "更新中")
_WINDOW = 40


def cases(seed):
    """Return a fresh stream of complete, flat dashboard dictionaries."""
    rng = Random(seed)

    def draw(limit):
        # Use the stable random() stream even for index selection.
        return int(rng.random() * limit)

    names = [f"{app}/{lane}" for app in _APPS for lane in _LANES]
    size = len(names)
    order = list(range(size))
    queued = [draw(12) for _ in names]
    completed = [draw(10_000) for _ in names]
    held = None
    resume = -1
    frames = []

    for minute in range(_WINDOW * len(_NOTES)):
        # Pause one worker pool per window. Arrivals can still be queued.
        window, offset = divmod(minute, _WINDOW)
        if offset == 8:
            held = draw(size)
            started = minute
            resume = minute + 5 + draw(8)
        elif minute == resume:
            held = None

        # An operator pins two different cards, with one rename in between.
        if minute in (37, 121):
            order.insert(0, order.pop(5 + draw(size - 5)))
        if minute == 81:
            names[draw(size)] += ' "β"'

        # One queue reports a new batch. Retain the latest counts elsewhere.
        lane = draw(size)
        queued[lane] += 1 + draw(6)
        if lane != held:
            served = min(queued[lane], 1 + draw(8))
            queued[lane] -= served
            completed[lane] += served

        record = {"minute": minute, "queued": sum(queued), "completed": sum(completed)}
        for i in order:
            title = names[i]
            depth = queued[i]
            if i == held:
                status, label = "paused", _NOTES[window]
            elif depth >= 10:
                status, label = "busy", "High backlog"
            else:
                status, label = ("ready" if depth else "idle"), None
            record[title + ".queued"] = depth
            record[title + ".completed"] = completed[i]
            record[title + ".status"] = status
            record[title + ".running"] = i != held
            record[title + ".label"] = label
            if i == held:
                record[title + ".since"] = started
        frames.append(record)

    return {"queue-dashboard": frames}
