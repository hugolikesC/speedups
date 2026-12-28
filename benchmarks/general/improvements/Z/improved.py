"""Answer historical slot reads by keeping only unresolved effects."""


def _schedule(reads):
    groups = {}
    for i, (cut, _) in enumerate(reads):
        if cut in groups:
            groups[cut].append(i)
        else:
            groups[cut] = [i]
    count = len(groups)
    low, high = min(groups), max(groups)
    if 4 * (high - low + 1) <= count * count.bit_length():
        order = [t for t in range(low, high + 1) if t in groups]
    else:
        order = sorted(groups)
    return groups, order


def _paint(i, tile, out, newer):
    while i is not None:
        patches = out[i]
        if len(patches) == 1:
            start, pixels = patches[0]
            tile = tile[:start] + pixels + tile[start + len(pixels):]
        elif patches:
            buf = bytearray(tile)
            for start, pixels in reversed(patches):
                buf[start:start + len(pixels)] = pixels
            tile = bytes(buf)
        out[i] = tile
        i = newer[i]
    return 0


def _recent(i, menu, out, newer):
    while i is not None:
        chosen = out[i]
        if chosen:
            if len(chosen) < 6:
                for command in menu:
                    if command not in chosen:
                        chosen.append(command)
                        if len(chosen) == 6:
                            break
            menu = tuple(chosen)
        out[i] = menu
        i = newer[i]
    return 0


def _admit(i, state, out, newer):
    freed = 0
    while i is not None:
        deltas = out[i]
        if deltas:
            freed += len(deltas)
            cap, used, refused = state
            for delta in reversed(deltas):
                used += delta
                if used > cap:
                    refused += used - cap
                    used = cap
                elif used < 0:
                    used = 0
            state = cap, used, refused
        out[i] = state
        i = newer[i]
    return freed


def _boundary(rows, stop, reads, groups, order, pending):
    """Find the left edge of the overlapping histories that reach stop."""
    need = set(pending)
    pos = len(order)
    while stop:
        if pos and order[pos - 1] == stop:
            pos -= 1
            need.update(reads[i][1] for i in groups[stop])
        low = order[pos - 1] if pos else 0
        for p in range(stop - 1, low - 1, -1):
            row = rows[p]
            if row[1]:
                need.discard(row[0])
                if not need:
                    return p, pos
        stop = low
    return 0, 0


def _bridge(rows, stop, reads, groups, order, pending, out, newer, limit):
    """Replay an unfinished block forward and supply bases for the saved suffix."""
    if stop <= limit:
        start, pos = 0, 0
    else:
        start, pos = _boundary(rows, stop, reads, groups, order, pending)
    cuts = order[pos:]
    del order[pos:]
    last = {}
    for cut in cuts:
        for i in groups[cut]:
            last[reads[i][1]] = i
    for key in pending:
        last[key] = None
    live = dict.fromkeys(last, (50, 0, 0))
    lookup = live.get
    for pos in range(len(cuts) + 1):
        end = cuts[pos] if pos < len(cuts) else stop
        for p in range(start, end):
            slot, reset, value = rows[p]
            state = lookup(slot)
            if state is None:
                continue
            if reset:
                live[slot] = value
            else:
                cap, used, refused = state
                used += value
                if used > cap:
                    refused += used - cap
                    used = cap
                elif used < 0:
                    used = 0
                live[slot] = cap, used, refused
        if pos < len(cuts):
            for i in groups[end]:
                key = reads[i][1]
                out[i] = live[key]
                if last[key] == i:
                    del live[key]
        start = end
    for key, i in pending.items():
        _admit(i, live[key], out, newer)
    pending.clear()


def improved(payload):
    kind, rows, reads = payload
    if not reads:
        return ()
    tile = kind == "tile"
    menu = kind == "menu"
    q = len(reads)
    if tile:
        initial, finish = bytes(64), _paint
        missing = [(1 << 64) - 1] * q
    elif menu:
        initial, finish = (), _recent
    elif kind == "garage":
        initial, finish = (50, 0, 0), _admit
    else:
        raise ValueError("unknown application")

    groups, order = _schedule(reads)
    # Until a read is resolved its output cell stores its own reverse edits.
    out = [None] * q
    newer = [None] * q
    pending = {}
    lookup = pending.get
    limit = room = 4 * q + 64
    while order:
        cut = order.pop()
        for i in groups[cut]:
            key = reads[i][1]
            newer[i] = lookup(key)
            pending[key] = i
            out[i] = []

        stop = order[-1] if order else 0
        for p in range(cut - 1, stop - 1, -1):
            slot, reset, value = rows[p]
            head = lookup(slot)
            if head is None:
                continue
            if reset:
                base = value
            elif tile:
                start, pixels = value
                need = missing[head]
                rest = need & ~(((1 << len(pixels)) - 1) << start)
                if rest == need:
                    continue
                out[head].append(value)
                missing[head] = rest
                if rest:
                    continue
                base = initial
            elif menu:
                recent = out[head]
                if value in recent:
                    continue
                recent.append(value)
                if len(recent) < 6:
                    continue
                base = initial
            else:
                # Combine monotone runs without knowing the capacity yet.
                deltas = out[head]
                if deltas and (deltas[-1] >= 0) == (value >= 0):
                    deltas[-1] += value
                else:
                    deltas.append(value)
                    room -= 1
                    if not room:
                        # Row p is saved. Only the unknown part before p needs a base.
                        _bridge(rows, p, reads, groups, order, pending, out, newer, limit)
                        room = limit
                        break
                continue

            room += finish(head, base, out, newer)
            del pending[slot]
            if not pending:
                break

    for head in pending.values():
        finish(head, initial, out, newer)
    return tuple(out)
