"""Share a pure second stage within one ordered batch."""


def run(prepare, finish, items):
    n = len(items)
    try:
        if n < 2:
            return (finish(prepare(items[0])),) if n else ()
        out = []
        append = out.append
        kind = table = banks = None
        limit = 128
        start = gap = 0
        width = 16
        while start < n:
            stop = min(start + width, n)
            hits = 0
            for i in range(start, stop):
                key = prepare(items[i])
                tag = type(key)
                if tag is kind:
                    if key == last:
                        append(out[where])
                        hits += 1
                        continue
                elif tag is not int and tag is not str and tag is not bytes:
                    append(finish(key))
                    continue
                elif kind is None:
                    append(finish(key))
                    kind, last, where = tag, key, i
                    continue

                # One register until a different eligible value appears.
                if table is None:
                    if i + 1 == n:
                        append(finish(key))
                        continue
                    table = {last: where}
                    used = 1
                if tag is not kind:
                    # Build separate dictionaries only for mixed traffic.
                    if banks is None:
                        banks = {kind: table}
                    table = banks.get(tag)
                    if table is None:
                        banks[tag] = table = {}
                    kind = tag

                # Store positions, so any final value can be a hit.
                prior = table.get(key)
                if prior is None:
                    answer = finish(key)
                    if used == limit:
                        banks = None
                        table.clear()
                        used = 0
                        limit = 128
                    table[key] = i
                    used += 1
                else:
                    answer = out[prior]
                    limit = 4096
                    hits += 1
                append(answer)
                last, where = key, i

            if stop == n:
                break
            if hits:
                start = stop
                width = 64 if hits > 1 else 16
                gap = 0
            else:
                # Keep checking for a change in traffic after a cold prefix.
                width = 16
                gap = min(256, gap * 2 + 16)
                start = min(n, stop + gap)
                for item in items[stop:start]:
                    append(finish(prepare(item)))
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(out)
