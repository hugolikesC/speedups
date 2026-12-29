"""Look for recurring keys at both stages during a single ordered pass."""


def _eligible(kind):
    return kind is int or kind is str or kind is bytes


def _gather(keys, chosen, table, results, miss):
    # A table entry is an output position, never a sentinel in the value domain.
    for pos, key in enumerate(keys, len(results)):
        if type(key) is chosen:
            previous = table.setdefault(key, pos)
            if previous != pos:
                results.append(results[previous])
                continue
        results.append(miss(key))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        values = tuple(map(finish, map(prepare, items)))
        if len(values) != n:
            raise RuntimeError("callback raised StopIteration")
        return values

    before, after = {}, {}
    before_type = after_type = None
    results = []
    start = 0
    span = 128
    try:
        while start < n:
            # Stagger the probes by half a sample and shorten the last groups.
            remaining = n - start
            width = remaining if remaining <= 32 else min(span, remaining // 2)
            span = 120 if span == 128 else 128
            end = start + width
            sample_end = start + 16 if width > 32 else end
            if len(before) + width > 4096:
                before.clear()
            if len(after) + width > 4096:
                after.clear()

            raw_kind = mid_kind = None
            raw_hit = mid_hit = False
            for pos in range(start, end):
                if pos == sample_end and not (raw_hit and mid_hit):
                    tail = items[pos:end]
                    if raw_hit:
                        _gather(tail, raw_kind, before, results,
                                lambda x: finish(prepare(x)))
                    elif mid_hit:
                        _gather(map(prepare, tail), mid_kind, after, results, finish)
                    else:
                        results.extend(map(finish, map(prepare, tail)))
                    # map can mistake a callback exception for exhaustion.
                    if len(results) != end:
                        raise RuntimeError("callback raised StopIteration")
                    break

                item = items[pos]
                kind = type(item)
                if raw_kind is None and _eligible(kind):
                    raw_kind = kind
                    if kind is not before_type:
                        before.clear()
                        before_type = kind
                if kind is raw_kind:
                    previous = before.setdefault(item, pos)
                    if previous != pos:
                        raw_hit = True
                        results.append(results[previous])
                        continue

                value = prepare(item)
                kind = type(value)
                if mid_kind is None and _eligible(kind):
                    mid_kind = kind
                    if kind is not after_type:
                        after.clear()
                        after_type = kind
                if kind is mid_kind:
                    previous = after.setdefault(value, pos)
                    if previous != pos:
                        mid_hit = True
                        results.append(results[previous])
                        continue
                results.append(finish(value))
            start = end
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(results)
