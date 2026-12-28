"""Emit readiness for the initial collection and every whole-slot edit."""

from collections import deque


def _audio(samples):
    return min(samples) >= -32768 and max(samples) < 32768


def _roster(people):
    return len(set(people)) == len(people)


def _short_pages(initial, edits):
    # When validation is cheap, store one flag per slot and update only flips.
    ok = list(map(str.isprintable, initial))
    errors = ok.count(False)
    answers = [not errors]
    for i, page in edits:
        passed = page.isprintable()
        if passed != ok[i]:
            ok[i] = passed
            errors += -1 if passed else 1
        answers.append(not errors)
    return tuple(answers)


def _stream(test, initial, edits):
    # Slot i is in the queue exactly when waiting[i] holds an unchecked value.
    waiting = list(initial)
    queue = deque(range(len(waiting)))
    answers = [False] * (len(edits) + 1)
    events = enumerate(edits, 1)
    pos = 0
    while True:
        while queue:
            blocker = queue.popleft()
            value = waiting[blocker]
            waiting[blocker] = None
            if not test(value):
                break
        else:
            # No unresolved slots. Only the incoming part can change readiness.
            answers[pos] = True
            for pos, (blocker, value) in events:
                if not test(value):
                    break
                answers[pos] = True
            else:
                return tuple(answers)

        # Every reply stays false until a replacement fixes this blocker.
        for pos, (i, value) in events:
            if i == blocker:
                if test(value):
                    break
            else:
                if waiting[i] is None:
                    queue.append(i)
                waiting[i] = value
        else:
            return tuple(answers)


def competitor(payload):
    kind, initial, edits = payload
    if kind == "pages":
        if all(len(page) <= 32 for page in initial):
            return _short_pages(initial, edits)
        test = str.isprintable
    elif kind == "audio":
        test = _audio
    elif kind == "roster":
        test = _roster
    else:
        raise ValueError(kind)
    return _stream(test, initial, edits)
