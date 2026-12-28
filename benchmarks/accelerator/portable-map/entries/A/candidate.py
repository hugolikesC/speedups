"""Map with bounded, batch-local reuse on changing streams."""


def _eligible(items):
    kind = type(items[0])
    if kind is not int and kind is not bytes and kind is not str:
        return False
    for item in items:
        if type(item) is not kind:
            return False
    return True


def run(function, items):
    n = len(items)
    if n < 64 or not _eligible(items):
        result = tuple(map(function, items))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    out = []
    memo = {}
    width = 512
    try:
        if items[0] == items[-1] and items.count(items[0]) == n:
            return (function(items[0]),) * n

        while len(out) < n:
            start = len(out)
            if memo:
                # Consume the cached prefix. No user code runs inside this try.
                try:
                    out.extend(map(memo.__getitem__, items[start:start + 4096]))
                    continue
                except KeyError:
                    start = len(out)

            block = items[start:start + width]
            size = len(block)
            if len(memo) + size > 4096:
                memo.clear()

            skip = False
            if not memo and size >= 256:
                probe = block[:16] + block[16:-16:8] + block[-16:]
                skip = len(set(probe)) == len(probe)

            if not skip:
                pending = dict.fromkeys(block)
                if memo:
                    for key in memo.keys() & pending.keys():
                        del pending[key]
                # At least one in eight positions can reuse an answer.
                if len(pending) * 8 <= size * 7:
                    if not memo:
                        memo = pending
                    for key in pending:
                        memo[key] = function(key)
                    del pending
                    out.extend(map(memo.__getitem__, block))
                    width = 512
                    continue
                del pending

            memo.clear()
            out.extend(map(function, block))
            # map treats an early StopIteration as ordinary exhaustion.
            if len(out) != start + size:
                raise RuntimeError("callback raised StopIteration")
            width = min(4096, width * 2)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(out)
