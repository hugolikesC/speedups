"""Switch between direct mapping and shared finish results at block boundaries."""


def _sample(seq):
    return seq[:8] + seq[8::max(1, len(seq) // 32)]


def _reuse(finish, block, known):
    if known:
        try:
            return tuple(map(known.__getitem__, block)), True
        except KeyError:
            pass
    fresh = dict.fromkeys(block)
    if known:
        from itertools import filterfalse
        fresh = tuple(filterfalse(known.__contains__, fresh))
    known.update(zip(fresh, map(finish, fresh)))
    return tuple(map(known.__getitem__, block)), 4 * len(fresh) <= 3 * len(block)


def _project(prepare, finish, items):
    known = {}
    output = []
    active = False
    previous = None
    for start in range(0, len(items), 1024):
        block = tuple(map(prepare, items[start:start + 1024]))
        if block == previous:
            output.extend(reply)
            continue
        previous = block
        first = block[0]
        if first == block[-1] and block.count(first) == len(block):
            if first not in known:
                known[first] = finish(first)
            reply = (known[first],) * len(block)
            active = True
        else:
            if not active:
                probe = _sample(block)
                keys = set(probe)
                hits = len(probe) - len(keys)
                if hits < 2 and known:
                    hits += sum(map(known.__contains__, keys))
                active = hits >= 2
            if active:
                reply, active = _reuse(finish, block, known)
            else:
                reply = tuple(map(finish, block))
                if start + len(block) < len(items):
                    known.update(zip(probe, _sample(reply)))
        if len(block) == len(items):
            return reply
        output.extend(reply)
    return tuple(output)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    probe = _sample(items)
    diversity = len(set(probe))
    if len(probe) - diversity < 2:
        return _project(prepare, finish, items)
    if diversity == 1 and items.count(items[0]) == len(items):
        return (finish(prepare(items[0])),) * len(items)
    distinct = dict.fromkeys(items)
    keys = tuple(distinct)
    distinct.update(zip(keys, _project(prepare, finish, keys)))
    return tuple(map(distinct.__getitem__, items))
