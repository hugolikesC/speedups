"""Share output positions for exact primitive keys in a two-stage map."""


def _repeated_kind(items):
    # Look at a short run and a few spaced positions without calling either stage.
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    stride = 1 + len(items) // 16
    sample = items[:8] + items[8::stride]
    keys = [x for x in sample if type(x) is kind]
    return kind if len(set(keys)) < len(keys) else None


def run(prepare, finish, items):
    try:
        if not items:
            return ()
        if len(items) == 1:
            return (finish(prepare(items[0])),)

        raw_kind = _repeated_kind(items)
        raw_slots = {} if raw_kind is not None else None
        tables = {}
        active = None
        resident = 0
        output = []
        append = output.append

        for i, item in enumerate(items):
            if raw_slots is not None and type(item) is raw_kind:
                prior = raw_slots.get(item)
                if prior is not None:
                    append(output[prior])
                    continue
                if len(raw_slots) == 4096:
                    raw_slots.clear()
                raw_slots[item] = i

            value = prepare(item)
            kind = type(value)
            if kind is not active:
                if kind is not int and kind is not str and kind is not bytes:
                    append(finish(value))
                    continue
                active = kind
                table = tables.get(kind)
                if table is None:
                    table = tables[kind] = {}

            if resident == 4096:
                prior = table.get(value)
                if prior is not None:
                    append(output[prior])
                    continue
                # Drop at least a third of the entries on a full-cache miss.
                victim = max(tables.values(), key=len)
                resident -= len(victim)
                victim.clear()

            # A new key gets this position. Every hit points strictly backward.
            prior = table.setdefault(value, i)
            if prior == i:
                resident += 1
                append(finish(value))
            else:
                append(output[prior])
        return tuple(output)
    except StopIteration as exc:
        raise RuntimeError("map callback raised StopIteration") from exc
