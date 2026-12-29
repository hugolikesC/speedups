"""Interleave the two stages and index prepared values in adaptive bursts."""


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        answer = tuple(map(finish, map(prepare, items)))
        if len(answer) != n:
            raise RuntimeError("callback raised StopIteration")
        return answer

    integers, texts, octets = {}, {}, {}
    current = None
    used = 0
    out = []
    emit = out.append
    start, width, gap = 0, 16, 0
    try:
        while start < n:
            stop = min(start + width, n)
            misses = 0
            for i in range(start, stop):
                key = prepare(items[i])
                kind = type(key)
                if kind is not current:
                    if kind is int:
                        table = integers
                    elif kind is str:
                        table = texts
                    elif kind is bytes:
                        table = octets
                    else:
                        misses += 1
                        emit(finish(key))
                        continue
                    current = kind
                    lookup = table.get

                # An index into the existing output leaves all results opaque.
                position = lookup(key)
                if position is not None:
                    emit(out[position])
                    continue
                emit(finish(key))
                if used == 4096:
                    integers.clear()
                    texts.clear()
                    octets.clear()
                    used = 0
                table[key] = i
                used += 1
                misses += 1

            span = stop - start
            start = stop
            if start == n:
                break
            if 8 * misses <= 7 * span:
                width = min(256, width * 4)
                gap = 0
                continue
            if gap and misses < span:
                # A first hit after a cold stretch merits a closer look.
                width, gap = 32, 0
                continue

            width = 16
            gap = min(255, 2 * gap + 63)
            remaining = n - start
            # Leave room to notice a new pattern even near the end.
            skip = min(gap, remaining // 2) if remaining > 2 * width else remaining
            stop = start + skip
            out.extend(map(finish, map(prepare, items[start:stop])))
            # A map ends early if either callback raises StopIteration.
            if len(out) != stop:
                raise RuntimeError("callback raised StopIteration")
            start = stop
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
