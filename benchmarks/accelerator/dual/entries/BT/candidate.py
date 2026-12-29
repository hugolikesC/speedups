"""Bounded direct lookups with independent backoff for two pure operations."""


def _complete(values, expected):
    # A callback can terminate map early without propagating StopIteration.
    if len(values) != expected:
        raise RuntimeError("callback raised StopIteration")
    return values


def _backoff(hits, visits, pause):
    if 16 * hits >= visits:
        return 0
    return min(1024, pause * 2 + 128)


def run(prepare, finish, items):
    """Resolve one item at a time, keeping final answers at both stages."""
    n = len(items)
    if n < 16:
        return _complete(tuple(map(finish, map(prepare, items))), n)

    width = 1 << min(10, (n - 1).bit_length())
    mask = width - 1
    inputs = [None] * width
    direct = [None] * width
    prepared = [None] * width
    finished = [None] * width
    raw_retry = mid_retry = raw_pause = mid_pause = 0
    results = []
    start = 0
    try:
        while start < n:
            raw_on = start >= raw_retry
            mid_on = start >= mid_retry
            if not raw_on and not mid_on:
                stop = min(n, raw_retry, mid_retry)
                results.extend(map(finish, map(prepare, items[start:stop])))
                _complete(results, stop)
                start = stop
                continue

            stop = min(n, start + 64)
            raw_hits = mid_hits = 0
            slot = -1
            for item in items[start:stop]:
                if raw_on:
                    kind = type(item)
                    if kind is int or kind is str or kind is bytes:
                        slot = hash(item) & mask
                        old = inputs[slot]
                        if type(old) is kind and old == item:
                            results.append(direct[slot])
                            raw_hits += 1
                            continue
                    else:
                        slot = -1

                value = prepare(item)
                if mid_on and ((kind := type(value)) is int or kind is str or kind is bytes):
                    index = hash(value) & mask
                    old = prepared[index]
                    if type(old) is kind and old == value:
                        answer = finished[index]
                        mid_hits += 1
                    else:
                        answer = finish(value)
                        prepared[index] = value
                        finished[index] = answer
                else:
                    answer = finish(value)

                if slot >= 0:
                    inputs[slot] = item
                    direct[slot] = answer
                results.append(answer)

            # Each layer charges only the positions that reached it.
            count = stop - start
            if raw_on:
                raw_pause = _backoff(raw_hits, count, raw_pause)
                raw_retry = stop + raw_pause
            if mid_on:
                mid_pause = _backoff(mid_hits, count - raw_hits, mid_pause)
                mid_retry = stop + mid_pause
            start = stop
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(results)
