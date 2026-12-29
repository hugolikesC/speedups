"""Look for repeated requests and recurring intermediate values independently."""


def _input_kind(block, kind, answers):
    # Adjacent pairs sampled from the end also see a change near the tail.
    t = type(block[-1])
    if t is not int and t is not str and t is not bytes:
        return None
    if t is not kind or block[-1] not in answers:
        step = max(2, (len(block) + 15) // 16)
        probe = block[::-step] + block[-2::-step]
        for x in probe:
            if type(x) is not t:
                return None
        if len(set(probe)) == len(probe):
            return None
    for x in block:
        if type(x) is not t:
            return None
    return t


def _direct(prepare, finish, items):
    result = tuple(map(finish, map(prepare, items)))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(prepare, finish, items):
    if len(items) < 24:
        return _direct(prepare, finish, items)
    from itertools import islice
    source = middle = None
    answers, done = {}, {}
    out = []
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        keys = block
        group = _input_kind(block, source, answers)
        if group is not None:
            if group is not source:
                source = group
                answers.clear()
            x = block[0]
            if x == block[-1] and block.count(x) == len(block):
                one = (answers[x],) if x in answers else _direct(prepare, finish, (x,))
                if len(answers) < 3072:
                    answers[x] = one[0]
                out.extend(one * len(block))
                continue
            if answers:
                try:
                    replay = tuple(map(answers.__getitem__, block))
                except KeyError:
                    pass
                else:
                    out.extend(replay)
                    continue
            keys = dict.fromkeys(block)
            if len(answers) + len(keys) > 3072:
                answers.clear()
            if answers:
                keys = tuple(x for x in keys if x not in answers)

        # Each iteration resolves this item's result before requesting another.
        values = out if group is None else []
        limit = len(values) + len(keys)
        stream = map(prepare, keys)
        misses = 0
        for value in stream:
            t = type(value)
            if t is middle:
                if value in done:
                    values.append(done[value])
                    misses = 0
                    continue
            elif (middle is None or not misses) and (t is int or t is str or t is bytes):
                middle = t
                done.clear()
            try:
                result = finish(value)
            except StopIteration as exc:
                raise RuntimeError("callback raised StopIteration") from exc
            if t is middle:
                if len(done) >= 4096:
                    done.clear()
                done[value] = result
            values.append(result)
            misses += 1
            if misses == 24:
                # Bypass the lookup on a stretch of misses. Leave a tail
                # for another attempt, even in the last partial block.
                stop = len(values)
                gap = min(192, (limit - stop) // 2)
                values.extend(map(finish, islice(stream, gap)))
                if len(values) != stop + gap:
                    raise RuntimeError("callback raised StopIteration")
                misses = 0
        if len(values) != limit:
            raise RuntimeError("callback raised StopIteration")
        if group is not None:
            answers.update(zip(keys, values))
            out.extend(map(answers.__getitem__, block))
    return tuple(out)
