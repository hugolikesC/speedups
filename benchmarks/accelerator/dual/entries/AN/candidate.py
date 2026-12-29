"""Find a complete input period or cache one stage of an ordered map."""


def _eligible(kind):
    return kind is int or kind is str or kind is bytes


def _pattern(items):
    """Positive for a verified period, negative for local reuse, zero otherwise."""
    first = previous = items[0]
    kind = type(first)
    if not _eligible(kind):
        return 0

    for gap in range(1, min(4096, len(items) // 4) + 1):
        item = items[gap]
        if type(item) is not kind:
            return 0
        if item == first:
            # Every item before i has already passed the exact type check.
            for i in range(gap + 1, len(items)):
                value = items[i]
                if type(value) is not kind or value != items[i - gap]:
                    return -1
            return gap
        if item == previous:
            return -1
        previous = item
    return 0


def _apply(evaluate, source, size):
    """Use the needed prefix to decide whether to keep looking up answers."""
    first = next(source)
    out = [evaluate(first)]
    kind = type(first)
    consume = evaluate
    if _eligible(kind):
        saved = {first: out[0]}
        sample = min(size, 4096, max(16, size // 8))
        hits = adjacent = 0
        previous = first
        for _ in range(1, sample):
            key = next(source)
            if type(key) is not kind:
                out.append(evaluate(key))
                continue
            if key in saved:
                answer = saved[key]
                hits += 1
                adjacent += key == previous
            else:
                answer = saved[key] = evaluate(key)
            previous = key
            out.append(answer)

        if hits * 8 >= sample and hits == adjacent:
            value = saved[previous]
            saved.clear()

            def consume(key):
                nonlocal previous, value
                if type(key) is not kind:
                    return evaluate(key)
                if key != previous:
                    previous, value = key, evaluate(key)
                return value
        elif hits * 8 >= sample:
            def consume(key):
                if type(key) is not kind:
                    return evaluate(key)
                if key in saved:
                    return saved[key]
                answer = evaluate(key)
                if len(saved) < 4096:
                    saved[key] = answer
                return answer

    out.extend(map(consume, source))
    return tuple(out)


def run(prepare, finish, items):
    n = len(items)
    gap = _pattern(items) if n > 16 else 0
    if gap > 0:
        items = items[:gap]
    try:
        if len(items) <= 16:
            result = tuple(map(finish, map(prepare, items)))
        elif gap < 0:
            result = _apply(lambda x: finish(prepare(x)), iter(items), n)
        else:
            result = _apply(finish, map(prepare, items), len(items))
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    # map treats a callback's StopIteration as early exhaustion.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    if gap > 0:
        copies, tail = divmod(n, gap)
        return result * copies + result[:tail]
    return result
