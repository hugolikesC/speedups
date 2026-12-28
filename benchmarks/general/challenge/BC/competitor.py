"""Eager repair of immutable outputs after ordered, fixed-position edits."""


def _stock(initial):
    changes = list(initial)
    out = []
    level = 32
    for quantity in changes:
        raw = level + quantity
        level = 0 if raw < 0 else 64 if raw > 64 else raw
        out.append((level, raw - level))
    n = len(out)

    def update(patch):
        for i, quantity in patch:
            changes[i] = quantity
        done = -1
        for i, _ in patch:
            if i <= done:
                continue
            level = out[i - 1][0] if i else 32
            while i < n:
                raw = level + changes[i]
                level = 0 if raw < 0 else 64 if raw > 64 else raw
                old = out[i][0]
                out[i] = (level, raw - level)
                if level == old:
                    break
                i += 1
            done = i

    return out, update


def _document(initial):
    n = len(initial)
    numbers = [0] * (n + 1)  # numbers[-1] is the initial zero.
    tails = [None] * n
    out = list(initial)
    count = 0
    for i, text in enumerate(initial):
        if text.startswith("* "):
            count += 1
            numbers[i] = count
            tails[i] = ". " + text[2:]
            out[i] = str(count) + tails[i]
        else:
            count = 0

    def update(patch):
        for i, text in patch:
            if text.startswith("* "):
                tails[i] = ". " + text[2:]
            else:
                tails[i] = None
                out[i] = text
        done = -1
        for i, _ in patch:
            if i <= done:
                continue
            count = numbers[i - 1]
            while i < n:
                tail = tails[i]
                if tail is None:
                    count = 0
                else:
                    count += 1
                    out[i] = str(count) + tail
                if numbers[i] == count:
                    break
                numbers[i] = count
                i += 1
            done = i

    return out, update


def _sensor(initial):
    out = []
    reset = bytearray(len(initial) + 1)
    reset[-1] = 1
    last = 0
    for i, (base, a, b, c, d) in enumerate(initial):
        if base is not None:
            reset[i] = 1
            last = base
        a += last
        b += a
        c += b
        last = c + d
        out.append((a, b, c, last))

    def update(patch):
        # New packets are boundaries until their own turn. Each span is shifted
        # at most once, even if several edits affect one uninterrupted stream.
        if len(patch) > 1:
            for i, _ in patch:
                reset[i] = 1
        for i, (base, a, b, c, d) in patch:
            reset[i] = base is not None
            if base is None:
                base = out[i - 1][3] if i else 0
            a += base
            b += a
            c += b
            d += c
            shift = d - out[i][3]
            out[i] = (a, b, c, d)
            if shift and not reset[i + 1]:
                lo = i + 1
                hi = reset.find(1, lo)
                out[lo:hi] = [(w + shift, x + shift, y + shift, z + shift)
                              for w, x, y, z in out[lo:hi]]

    return out, update


def competitor(payload):
    kind, initial, requests = payload
    if not requests:
        return ()
    if kind == "stock":
        out, update = _stock(initial)
    elif kind == "document":
        out, update = _document(initial)
    else:
        out, update = _sensor(initial)

    n = len(out)
    whole = tuple(out)
    short_size = -1
    replies = []
    for edits, k in requests:
        if edits:
            # Only the final write at a given index is observable.
            update(edits if len(edits) == 1 else sorted(dict(edits).items()))
            whole = tuple(out)
            short_size = -1
        if k == n:
            replies.append(whole)
        else:
            if k != short_size:
                short = whole[:k]
                short_size = k
            replies.append(short)
    return tuple(replies)
