"""Reuse adjacent and recurring intermediate results during one ordered map."""


def run(prepare, finish, items):
    """Evaluate a pure two-stage map with bounded, job-local reuse."""
    try:
        if not items:
            return ()
        if len(items) == 1:
            return (finish(prepare(items[0])),)

        out = []
        append = out.append
        last_type = None
        tables = {}
        room = 4095  # One additional value may live in the run shortcut.
        credit = 32
        for item in items:
            value = prepare(item)
            kind = type(value)
            if kind is last_type:
                if value == previous:
                    append(answer)
                    continue
            elif kind is int or kind is str or kind is bytes:
                # Separate tables prevent even colliding str/bytes comparisons.
                last_type = kind
                table = tables.get(kind)
                if table is None:
                    tables[kind] = table = {}
                lookup = table.get
            else:
                append(finish(value))
                continue

            index = lookup(value)
            if index is None:
                answer = finish(value)
                credit -= 1
                # Keep probing after a dry spell, but save fewer misses.
                if credit >= 0 or credit == -8:
                    if not room:
                        tables.clear()
                        table.clear()
                        tables[kind] = table
                        room = 4095
                    table[value] = len(out)
                    room -= 1
                    if credit < 0:
                        # Five gaps of eight and three of seven span 61
                        # changes, shifting probes against short periods.
                        credit = -1 if (room & 7) < 3 else 0
            else:
                answer = out[index]
                credit = 32
            previous = value
            append(answer)
        return tuple(out)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
