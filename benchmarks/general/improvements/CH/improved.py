"""Readiness of every snapshot using a reverse interval cover."""


def _audio(samples):
    return min(samples) >= -32768 and max(samples) <= 32767


def _roster(people):
    return len(set(people)) == len(people)


def _short_text(initial, edits):
    """For cheap checks use eager flags and a count of failing slots."""
    flags = list(map(str.isprintable, initial))
    errors = flags.count(False)
    out = [not errors]
    for slot, page in edits:
        if page.isprintable() != flags[slot]:
            if flags[slot]:
                errors += 1
                flags[slot] = False
            else:
                errors -= 1
                flags[slot] = True
        out.append(not errors)
    return tuple(out)


def _cover(test, initial, edits):
    # Snapshot r follows r edits. Each version has a key smaller than the
    # first snapshot containing it. Negative keys index the initial tuple.
    n = len(initial)
    heads = list(range(-n, 0))
    previous = []
    for key, (slot, _) in enumerate(edits):
        previous.append(heads[slot])
        heads[slot] = key

    right = len(edits)
    out = [False] * (right + 1)
    batch = heads
    while True:
        # These are the only unresolved versions. Oldest first maximizes
        # the interval certified by the first failure.
        batch.sort()
        jump = right
        for key in batch:
            if key >= right:
                break
            if not test(initial[key] if key < 0 else edits[key][1]):
                jump = key
                break
        if jump == right:
            out[right] = True

        # A ready snapshot or a one-snapshot failure leaves exactly one
        # version to inspect when rewinding the latest edit.
        while jump >= right - 1:
            if right == 0:
                return tuple(out)
            right -= 1
            key = previous[right]
            if test(initial[key] if key < 0 else edits[key][1]):
                out[right] = True
                jump = right
            else:
                jump = key

        if jump < 0:
            return tuple(out)

        # The failing version covers snapshots jump+1 through right.
        # All unchecked versions in the old batch also disappear by jump.
        # Only the predecessors restored by this rewind can require tests.
        if right - jump > n:
            # At most one predecessor per slot survives the whole rewind.
            # Avoid copying an arbitrarily long slice into the sorting buffer.
            batch = [key for pos in range(jump, right)
                     if (key := previous[pos]) < jump]
        else:
            batch = previous[jump:right]
        right = jump


def improved(payload):
    """Return a plain tuple of booleans for the initial state and each edit."""
    kind, initial, edits = payload
    if kind == "pages":
        test = str.isprintable
    elif kind == "audio":
        test = _audio
    elif kind == "roster":
        test = _roster
    else:
        raise ValueError(kind)

    if not edits:
        return (all(map(test, initial)),)
    if len(initial) == 1:
        out = [test(initial[0])]
        out.extend(test(value) for _, value in edits)
        return tuple(out)

    # Refuse indexing for apparently cheap text. The endpoint samples guard
    # against a stream of large replacements after short initial pages.
    if (kind == "pages" and len(edits[0][1]) <= 32 and len(edits[-1][1]) <= 32
            and max(map(len, initial)) <= 32):
        return _short_text(initial, edits)
    return _cover(test, initial, edits)
