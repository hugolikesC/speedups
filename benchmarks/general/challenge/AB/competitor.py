"""Online group queries using an immutable byte column and a sparse edit overlay."""

from struct import Struct, error


def _column(labels):
    # Extract low bytes in bulk. Very wide integers retain the same filter.
    try:
        return Struct("<%dq" % len(labels)).pack(*labels)[::8]
    except (error, OverflowError):
        return bytes(x & 255 for x in labels)


def competitor(payload):
    kind, initial, rows, requests = payload
    column = _column(initial)
    changed = {}
    members = {}
    opened = set()
    out = []
    for edits, target, arg in requests:
        for i, new in edits:
            old = changed.get(i, initial[i])
            if new == old:
                continue
            prior = members.get(old)
            if prior is not None:
                prior.discard(i)
                if not prior and old not in opened:
                    del members[old]
            changed[i] = new
            dest = members.get(new)
            if dest is None:
                members[new] = {i}
            else:
                dest.add(i)

        if target not in opened:
            # On first use complete the delta set with untouched original rows.
            group = members.setdefault(target, set())
            code = target & 255
            find = column.find
            i = find(code)
            while i >= 0:
                if initial[i] == target and i not in changed:
                    group.add(i)
                i = find(code, i + 1)
            opened.add(target)
        else:
            group = members[target]

        if kind == "notify":
            send = []
            for i in sorted(group):
                subscriber, mask = rows[i]
                if mask & arg:
                    send.append(subscriber)
            out.append(tuple(send))
        elif kind == "fill":
            picks = []
            for i in sorted(group):
                lot, amount = rows[i]
                if amount >= arg:
                    picks.append((lot, arg))
                    arg = 0
                    break
                picks.append((lot, amount))
                arg -= amount
            out.append((tuple(picks), arg))
        elif kind == "dispatch":
            # Minimize (distance, original row) without sorting or comparing IDs.
            x, y = arg
            winner = None
            for i in group:
                vehicle, u, v = rows[i]
                d = abs(x - u) + abs(y - v)
                if winner is None or d < cost or (d == cost and i < winner):
                    winner, cost = i, d
            out.append(None if winner is None else (cost, rows[winner][0]))
        else:
            raise ValueError(kind)
    return tuple(out)
