"""Ordered two-stage mapping with a sampled input index and online result reuse."""


def _indexable(block, kind, have_index):
    if kind is not int and kind is not str and kind is not bytes:
        return False
    n = len(block)
    if not have_index and n >= 64:
        # Pair a short prefix with grid points and their immediate successors.
        step = 1 << (n.bit_length() // 2)
        probe = block[:step] + block[step:-1:step] + block[step + 1:-1:step] + block[-1:]
        for item in probe:
            if type(item) is not kind:
                return False
        if len(set(probe)) == len(probe):
            return False
    for item in block:
        if type(item) is not kind:
            return False
    return True


def _gather(table, block):
    if len(block) == 1:
        return (table[block[0]],)
    if len(table) == 1 and block[0] in table and block.count(block[0]) == len(block):
        return (table[block[0]],) * len(block)
    from operator import itemgetter
    return itemgetter(*block)(table)


def run(prepare, finish, items):
    if len(items) < 8:
        out = tuple(map(finish, map(prepare, items)))
        if len(out) != len(items):
            raise RuntimeError("callback raised StopIteration")
        return out

    output = []
    inputs = raw_type = mid_type = None
    answers = {}
    find = answers.get
    absent = object()
    for start in range(0, len(items), 4096):
        block = items[start:start + 4096]
        kind = type(block[0])
        if kind is not raw_type:
            inputs = None
            raw_type = kind
        if _indexable(block, kind, inputs is not None):
            if inputs is not None:
                try:
                    hits = _gather(inputs, block)
                except KeyError:
                    inputs = None
                else:
                    output.extend(hits)
                    continue
            inputs = dict.fromkeys(block)
            if len(inputs) == len(block):
                inputs = None
        else:
            inputs = None

        # map pulls one value at a time. Finish it before the next pull.
        results = [] if inputs is not None else output
        before = len(results)
        append = results.append
        try:
            for value in map(prepare, inputs or block):
                kind = type(value)
                if kind is not mid_type:
                    if kind is not int and kind is not str and kind is not bytes:
                        append(finish(value))
                        continue
                    answers.clear()
                    mid_type = kind
                answer = find(value, absent)
                if answer is absent:
                    answer = finish(value)
                    if len(answers) == 4096:
                        answers.clear()
                    answers[value] = answer
                append(answer)
        except StopIteration as exc:
            raise RuntimeError("finish raised StopIteration") from exc
        if len(results) - before != len(inputs or block):
            raise RuntimeError("prepare raised StopIteration")

        if inputs is not None:
            inputs.update(zip(inputs, results))
            if len(inputs) == 1:
                results = (results[0],) * len(block)
            else:
                results = _gather(inputs, block)
            if len(items) <= 4096:
                return results
            output.extend(results)
    return tuple(output)
