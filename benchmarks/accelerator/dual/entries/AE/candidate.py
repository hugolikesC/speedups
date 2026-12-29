"""Choose between input reuse, intermediate reuse and direct evaluation."""


def _kind(value):
    kind = type(value)
    return kind if kind is int or kind is str or kind is bytes else None


def run(prepare, finish, items):
    try:
        n = len(items)
        if n < 32:
            return tuple([finish(prepare(x)) for x in items])

        output = []
        by_input = {}
        by_value = {}
        raw_kind = value_kind = None
        start = 0
        span = 64
        while start < n:
            end = min(n, start + span)
            cut = min(end, start + 16)
            # Reserve room for every position even if every key is new.
            kind = _kind(items[start])
            if kind is not raw_kind or len(by_input) + end - start > 4096:
                by_input.clear()
                raw_kind = kind
            if len(by_value) + end - start > 4096:
                by_value.clear()

            raw_hits = value_hits = 0
            first_value = True
            for x in items[start:cut]:
                eligible = type(x) is raw_kind
                if eligible and x in by_input:
                    raw_hits += 1
                    output.append(by_input[x])
                    continue
                v = prepare(x)
                if first_value:
                    first_value = False
                    kind = _kind(v)
                    if kind is not value_kind:
                        by_value.clear()
                        value_kind = kind
                if type(v) is not value_kind:
                    result = finish(v)
                elif v in by_value:
                    value_hits += 1
                    result = by_value[v]
                else:
                    result = by_value[v] = finish(v)
                if eligible:
                    by_input[x] = result
                output.append(result)

            # Probe work is already in output. Specialize only the remainder.
            tail = items[cut:end]
            if raw_hits >= 2 and raw_hits >= value_hits:
                for x in tail:
                    if type(x) is not raw_kind:
                        output.append(finish(prepare(x)))
                    elif x in by_input:
                        output.append(by_input[x])
                    else:
                        result = by_input[x] = finish(prepare(x))
                        output.append(result)
                span = 256
            elif value_hits >= 2:
                for x in tail:
                    v = prepare(x)
                    if type(v) is not value_kind:
                        output.append(finish(v))
                    elif v in by_value:
                        output.append(by_value[v])
                    else:
                        result = by_value[v] = finish(v)
                        output.append(result)
                span = 256
            else:
                output.extend([finish(prepare(x)) for x in tail])
                span = min(1024, 2 * span)
            start = end
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("pipeline callback raised StopIteration") from error
