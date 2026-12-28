"""Blockwise first-use mapping for repeated immutable keys."""


def run(function, items):
    n = len(items)
    try:
        if n <= 2:
            if not n:
                return ()
            if n == 1:
                return (function(items[0]),)
            return function(items[0]), function(items[1])
        if n >= 128:
            kind = type(items[0])
            if kind is int or kind is str or kind is bytes:
                for x in items:
                    if type(x) is not kind:
                        break
                else:
                    return _blocks(function, items, kind)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error

    # map treats a callback's StopIteration as normal exhaustion.
    result = tuple(map(function, items))
    if len(result) != n:
        raise RuntimeError("callback raised StopIteration")
    return result


def _blocks(function, items, kind):
    from operator import itemgetter

    result, previous = [], ()
    sparse, dense = {}, None
    vacant = object()
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        if block == previous:
            result.extend(row)
            continue
        previous = block

        # Fold exact tandem repeats before constructing any key table.
        core = block
        while len(core) > 1 and len(core) % 2 == 0:
            mid = len(core) // 2
            if core[0] != core[mid] or core[:mid] != core[mid:]:
                break
            core = core[:mid]

        keys = dict.fromkeys(core)
        if 2 * len(keys) > len(block):
            row = tuple(map(function, block))
            if len(row) != len(block):
                raise RuntimeError("callback raised StopIteration")
        else:
            if kind is int and min(keys) >= -512 and max(keys) < 512:
                # Negative indices use the upper half of this list.
                if dense is None:
                    dense = [vacant] * 1024
                for x in keys:
                    if dense[x] is vacant:
                        dense[x] = function(x)
                table = dense
            else:
                if len(sparse) + len(keys) > 1024:
                    sparse.clear()
                for x in keys:
                    if x not in sparse:
                        sparse[x] = function(x)
                table = sparse
            if len(keys) == 1:
                row = (table[core[0]],) * len(block)
            else:
                row = itemgetter(*core)(table) * (len(block) // len(core))
        result.extend(row)
    return tuple(result)
