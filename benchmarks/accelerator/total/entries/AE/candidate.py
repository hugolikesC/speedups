"""Map two total stages with separate decisions for raw and prepared keys."""


def _runs(finish, stream):
    last = next(stream)
    answer = finish(last)
    known = {last: answer}
    output = [answer]
    for key in stream:
        if key != last:
            last = key
            if key in known:
                answer = known[key]
            else:
                answer = known[key] = finish(key)
        output.append(answer)
    return output


def _stages(prepare, finish, source):
    stream = map(prepare, source)
    n = len(source)
    if n < 64:
        return map(finish, stream)

    from itertools import chain, groupby, islice

    width = 2 * int(n ** 0.5)
    head = tuple(islice(stream, width))
    distinct = len(set(head))
    if width - distinct < 2:
        return chain(map(finish, head), map(finish, stream))

    values = chain(head, stream)
    if distinct <= width // 8 and sum(1 for _ in groupby(head)) <= width // 8:
        return _runs(finish, values)

    from functools import cache

    # Wrap our own function so no attributes of the caller are read.
    resolve = cache(lambda key: finish(key))
    return map(resolve, values)


def run(prepare, finish, items):
    n = len(items)
    if n and items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    width = 2 * int(n ** 0.5)
    distinct = len(set(items[:width]))
    if width - distinct < 2:
        return tuple(_stages(prepare, finish, items))

    # Only existing values change, so both key iterators keep the same order.
    answers = dict.fromkeys(items)
    answers.update(zip(answers, _stages(prepare, finish, answers)))
    return tuple(map(answers.__getitem__, items))
