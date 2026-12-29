"""Two job-local direct-mapped tables for an ordered pair of pure stages."""


def _source_type(items):
    # Only a repeated, exact primitive in the sample enables raw lookups.
    sample = items if len(items) <= 32 else items[:16] + items[-16:]
    seen = set()
    for item in sample:
        kind = type(item)
        if kind is int or kind is str or kind is bytes:
            tagged = (kind, item)
            if tagged in seen:
                return kind
            seen.add(tagged)
    return None


def run(prepare, finish, items):
    try:
        n = len(items)
        if n < 8:
            return tuple([finish(prepare(x)) for x in items])

        size = 1 << min(12, (n - 1).bit_length())
        mask = size - 1
        source = _source_type(items)
        if source is not None:
            positions = [None] * size
        middle = None
        out = []
        append = out.append

        for item in items:
            if source is not None and type(item) is source:
                slot = hash(item) & mask
                pos = positions[slot]
                if pos is not None and item == items[pos]:
                    append(out[pos])
                    continue
                positions[slot] = len(out)

            value = prepare(item)
            kind = type(value)
            if kind is middle:
                slot = hash(value) & mask
                if value == keys[slot]:
                    append(replies[slot])
                    continue
                result = finish(value)
                keys[slot] = value
                replies[slot] = result
            else:
                result = finish(value)
                if middle is None and (kind is int or kind is str or kind is bytes):
                    # Every slot starts as a valid pair. No result is a sentinel.
                    middle = kind
                    keys = [value] * size
                    replies = [result] * size
            append(result)
        return tuple(out)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
