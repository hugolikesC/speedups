"""An ordered two-stage map with bounded probes and job-local reuse."""


def _kind(value):
    kind = type(value)
    if kind is int or kind is str or kind is bytes:
        return kind
    return None


def _check_length(values, expected):
    # map treats a callback's StopIteration like the end of its input.
    if len(values) != expected:
        raise RuntimeError("callback raised StopIteration")


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        values = tuple(map(finish, map(prepare, items)))
        _check_length(values, n)
        return values

    from itertools import islice

    source = iter(items)
    out = []
    # Store positions, so no callback result is used as a miss marker.
    # Each reserved position is filled before the next item can use it.
    inputs, prepared = {}, {}
    input_kind = prepared_kind = None
    use_inputs = use_prepared = True
    base = min(128, 1 << (n.bit_length() // 2))
    width = base

    try:
        while len(out) < n:
            stop = min(n, len(out) + width)
            count = stop - len(out)
            batch = islice(source, count)
            if not use_inputs:
                batch = map(prepare, batch)

            early = late = 0
            for item in batch:
                if use_inputs:
                    if input_kind is None:
                        input_kind = _kind(item)
                    if type(item) is input_kind:
                        pos = inputs.get(item)
                        if pos is not None:
                            out.append(out[pos])
                            early += 1
                            continue
                        if len(inputs) == 4096:
                            inputs.clear()
                        inputs[item] = len(out)
                    value = prepare(item)
                else:
                    value = item

                if use_prepared:
                    if prepared_kind is None:
                        prepared_kind = _kind(value)
                    if type(value) is prepared_kind:
                        pos = prepared.get(value)
                        if pos is not None:
                            out.append(out[pos])
                            late += 1
                            continue
                        if len(prepared) == 4096:
                            prepared.clear()
                        prepared[value] = len(out)
                out.append(finish(value))

            _check_length(out, stop)
            if stop == n:
                break
            if early + late >= 2 and 16 * (early + late) >= count:
                # Keep the stages that contributed at least half the threshold.
                use_inputs = 32 * early >= count
                use_prepared = 32 * late >= count
                width = min(4 * width, 8 * base)
                continue

            # No compelling reuse. Stream a gap and retry only if enough remains.
            gap = max(8 * base, n // 3)
            if n - stop < gap + base:
                out.extend(map(finish, map(prepare, source)))
                _check_length(out, n)
                break
            out.extend(map(finish, map(prepare, islice(source, gap))))
            _check_length(out, stop + gap)
            use_inputs = use_prepared = True
            width = base
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error

    return tuple(out)
