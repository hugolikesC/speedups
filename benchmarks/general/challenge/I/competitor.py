"""Check a conjunction of independent predicates under ordered point updates."""

from collections import deque


def _board(page):
    for line in page:
        size = len(line)
        if size > 56:
            return False
        # Each tab adds at most seven characters. Expand only if uncertain.
        if size + 7 * line.count("\t") > 56 and len(line.expandtabs(8)) > 56:
            return False
    return True


def _stock(plan):
    units, changes = plan
    if units < 0:
        return False
    for change in changes:
        units += change
        if units < 0:
            return False
    return True


def _ink(tile):
    return tile.count(35) <= (3 * len(tile)) // 4


def _labels(initial, edits):
    # Truth testing is cheap. Two transitions can change the missing count.
    empty = [not text for text in initial]
    missing = sum(empty)
    answers = [not missing]
    for index, text in edits:
        if text:
            if empty[index]:
                empty[index] = False
                missing -= 1
        elif not empty[index]:
            empty[index] = True
            missing += 1
        answers.append(not missing)
    return tuple(answers)


def _deferred(test, initial, edits):
    """One failed witness, dense pending values and a deque of distinct keys."""
    clear = object()
    latest = [clear] * len(initial)
    order = deque()
    failed = None
    for index, value in enumerate(initial):
        if not test(value):
            failed = index
            start = index + 1
            latest[start:] = initial[start:]
            order.extend(range(start, len(initial)))
            break

    answers = [failed is None]
    repeated = False
    for index, value in edits:
        if failed is None:
            if not test(value):
                failed = index
        elif index != failed:
            if latest[index] is clear:
                order.append(index)
            latest[index] = value
        elif not test(value):
            repeated = True
        else:
            # Try the oldest pending key first. After repeated failed fixes,
            # try the opposite end, which can help on cyclic sweeps.
            take = order.pop if repeated else order.popleft
            repeated = False
            failed = None
            while order:
                other = take()
                candidate = latest[other]
                latest[other] = clear
                if not test(candidate):
                    failed = other
                    break
        answers.append(failed is None)
    return tuple(answers)


def competitor(payload):
    """Return the initial approval and every subsequent approval in order."""
    operation, initial, edits = payload
    if operation == "label":
        return _labels(initial, edits)
    if operation == "board":
        test = _board
    elif operation == "stock":
        test = _stock
    elif operation == "ink":
        test = _ink
    else:
        raise ValueError("unknown operation")
    return _deferred(test, initial, edits)
