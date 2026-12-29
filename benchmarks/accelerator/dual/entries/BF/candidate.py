"""Check one possible input period and reuse exact intermediate values."""


def _chain(prepare, finish, keys):
    # Keep the last eligible result alone until a different key needs a table.
    active = table = last = saved = None
    out = []
    for key in keys:
        value = prepare(key)
        kind = type(value)
        if kind is not active:
            answer = finish(value)
            if kind is not int and kind is not str and kind is not bytes:
                out.append(answer)
                continue
            active = kind
            table = None
        elif value == last:
            out.append(saved)
            continue
        elif table is None:
            answer = finish(value)
            table = {last: saved, value: answer}
        elif value in table:
            answer = table[value]
        else:
            answer = finish(value)
            if len(table) == 4096:
                table = None
            else:
                table[value] = answer
        last, saved = value, answer
        out.append(answer)
    return tuple(out)


def _periodic(items, step):
    # Bound temporary slices even for a long sequence with a short period.
    n = len(items)
    for start in range(step, n, 2048):
        end = min(start + 2048, n)
        if items[start:end] != items[start - step:end - step]:
            return False
    return True


def _groups(prepare, finish, items):
    out = []
    for start in range(0, len(items), 4096):
        part = items[start:start + 4096]
        lookup = dict.fromkeys(part)
        results = _chain(prepare, finish, lookup)
        if len(lookup) == 1:
            out.extend(results * len(part))
        elif len(part) == len(lookup):
            out.extend(results)
        else:
            lookup.update(zip(lookup, results))
            out.extend(map(lookup.__getitem__, part))
        del lookup, part
    return tuple(out)


def run(prepare, finish, items):
    try:
        n = len(items)
        if n < 2:
            return (finish(prepare(items[0])),) if n else ()
        if n < 4:
            return tuple([finish(prepare(x)) for x in items])
        first = items[0]
        kind = type(first)
        if kind is int or kind is str or kind is bytes:
            for key in items:
                if type(key) is not kind:
                    break
            else:
                count = items.count(first)
                if count == n:
                    return (finish(prepare(first)),) * n
                if count > 1:
                    step = items.index(first, 1)
                    if 1 < step <= 4096 and 2 * step <= n and _periodic(items, step):
                        base = _chain(prepare, finish, items[:step])
                        copies, tail = divmod(n, step)
                        return base * copies + base[:tail]
                    return _groups(prepare, finish, items)
                if items[-1] == items[-2] or items[n // 2] == items[n // 2 - 1]:
                    return _groups(prepare, finish, items)

        return _chain(prepare, finish, items)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
