"""Preview the oldest unassigned support ticket after each filter edit."""

from random import Random


_TOPICS = 8
_CHANNELS = 3
_BANDS = 3
_CALLBACK = 2
_SOON = 10
_KEYS = _TOPICS * _CHANNELS * _BANDS


def _key(topic, channel, band):
    return (topic * _CHANNELS + channel) * _BANDS + band


def project(row):
    topic, channel, age, target = row
    left = target - age
    return _key(topic, channel, 0 if left <= 0 else 1 if left <= _SOON else 2)


def special(rows, requests):
    """Build the first-position index from scratch for this snapshot."""
    first = [-1] * _KEYS
    index = len(rows)
    for topic, channel, age, target in reversed(rows):
        index -= 1
        left = target - age
        band = 0 if left <= 0 else 1 if left <= _SOON else 2
        first[(topic * _CHANNELS + channel) * _BANDS + band] = index
    return tuple(first[k] if 0 <= k < _KEYS else -1 for k in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def snapshot(surge):
        count = 1440 + pick(320) if surge else 600 + pick(240)
        targets = ((60, 120, 240), (5, 10, 15), (15, 30, 60))
        # One callback desk has just reopened, or all of them after a closure.
        reopened = pick(_TOPICS)
        tickets = []
        for _ in range(count):
            topic = pick(_TOPICS)
            choice = pick(20)
            if surge:
                channel = 0 if choice < 16 else 1 if choice < 19 else 2
            else:
                channel = 0 if choice < 11 else 1 if choice < 16 else 2
            target = targets[channel][pick(3)]
            if channel == _CALLBACK and (surge or topic == reopened):
                age = pick(5)
            else:
                window = (480 if surge else 300, 26, 90)[channel]
                age = min(pick(window), pick(window))
            tickets.append((topic, channel, age, target))
        tickets.sort(key=lambda row: row[2], reverse=True)
        return tuple(tickets)

    def edits():
        # Check overdue callbacks by topic, then inspect the other deadlines.
        channel = _CALLBACK
        wanted = [_key(t, channel, 0) for t in range(_TOPICS)]
        topic = _TOPICS - 1
        wanted.append(_key(topic, channel, 1))
        band = 2
        wanted.append(_key(topic, channel, band))
        for _ in range(16 + pick(13)):
            control = pick(3)
            if control == 0:
                topic = (topic + 1 + pick(_TOPICS - 1)) % _TOPICS
            elif control == 1:
                channel = (channel + 1 + pick(_CHANNELS - 1)) % _CHANNELS
            else:
                band = (band + 1 + pick(_BANDS - 1)) % _BANDS
            wanted.append(_key(topic, channel, band))
        return tuple(wanted)

    return {"ordinary": (snapshot(False), edits()),
            "adverse": (snapshot(True), edits())}
