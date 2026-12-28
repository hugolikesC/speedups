"""Resolve chains of read intervals from the last relevant assignment."""


def _tiles(node, tile, out):
    while node is not None:
        patches, i, node = node
        for offset, data in reversed(patches):
            tile = tile[:offset] + data + tile[offset + len(data):]
        out[i] = tile


def _garages(node, state, out):
    capacity, used, refused = state
    while node is not None:
        deltas, i, node = node
        for delta in reversed(deltas):
            used += delta
            if used < 0:
                used = 0
            elif used > capacity:
                refused += used - capacity
                used = capacity
        out[i] = (capacity, used, refused)


def _menus(node, older, out):
    while node is not None:
        recent, i, node = node
        # Keys are already newest first. Updating an existing key retains
        # its position, so the older menu can only supply missing entries.
        if recent:
            if len(recent) < 6:
                for command in older:
                    recent[command] = None
            older = tuple(recent)[:6]
        out[i] = older


def competitor(payload):
    kind, rows, reads = payload
    menu = kind == 'menu'
    if menu:
        initial, finish = (), _menus
    elif kind == 'tile':
        initial, finish = bytes(64), _tiles
    elif kind == 'garage':
        initial, finish = (50, 0, 0), _garages
    else:
        raise ValueError('unknown application')

    out = [None] * len(reads)
    order = sorted(range(len(reads)), key=reads.__getitem__, reverse=True)
    order.append(-1)  # Drain through the beginning after the earliest read.
    open_by_slot = {}
    lookup = open_by_slot.get
    pos = 0
    for i in order:
        cut, slot = reads[i] if i >= 0 else (0, None)
        if open_by_slot:
            while pos > cut:
                pos -= 1
                key, replacement, value = rows[pos]
                node = lookup(key)
                if node is None:
                    continue
                if replacement:
                    finish(node, value, out)
                elif menu:
                    recent = node[0]
                    recent[value] = None
                    if len(recent) < 6:
                        continue
                    # This interval defines a full menu regardless of its input.
                    finish(node, (), out)
                else:
                    node[0].append(value)
                    continue
                del open_by_slot[key]
                if not open_by_slot:
                    break

        if i >= 0:
            # Each node owns the edits before this cut and links to the
            # next later unresolved cut on the same slot.
            open_by_slot[slot] = ({} if menu else [], i, lookup(slot))
            pos = cut
    for node in open_by_slot.values():
        finish(node, initial, out)
    return tuple(out)
