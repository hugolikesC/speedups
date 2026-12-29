"""Map repeated keys in blocks using bulk dictionary lookups."""


def run(prepare, finish, items):
    size = len(items)
    if not size:
        return ()
    head = items[0]
    if head == items[-1] == items[size // 2] and items.count(head) == size:
        return (finish(prepare(head)),) * size
    if size < 8:
        return tuple(map(finish, map(prepare, items)))

    raw, middle = {}, {}

    def lookup(keys):
        from operator import itemgetter
        return itemgetter(*keys)

    def fill(table, distinct, transform):
        from itertools import filterfalse
        new = tuple(filterfalse(table.__contains__, distinct)) if table else tuple(distinct)
        if new:
            table.update(zip(new, transform(new)))

    def resolve(keys, table, transform):
        count = len(keys)
        key = keys[0]
        if key == keys[-1] == keys[count // 2] and keys.count(key) == count:
            if key not in table:
                table[key] = transform((key,))[0]
            return (table[key],) * count
        if table:
            gather = lookup(keys)
            try:
                return gather(table)
            except KeyError:
                pass

        # Different even strides visit disjoint even and odd positions.
        step = 2 * max(1, count // 64)
        sample = keys if step == 2 else keys[:16] + keys[16::step] + keys[17::step + 2]
        distinct = dict.fromkeys(sample)
        if len(distinct) == len(sample):
            if not table or not any(map(table.__contains__, sample)):
                return transform(keys)
        if not table:
            gather = lookup(keys)
        if step > 2:
            if 4 * len(distinct) <= len(sample):
                fill(table, distinct, transform)
                try:
                    return gather(table)
                except KeyError:
                    pass
            distinct = dict.fromkeys(keys)
        fill(table, distinct, transform)
        return gather(table)

    def finish_batch(values):
        return tuple(map(finish, values))

    def convert(group):
        return resolve(tuple(map(prepare, group)), middle, finish_batch)

    width = 2048
    if size <= width or len(set(items[::(size // 64)])) <= 16:
        return resolve(items, raw, convert)
    output = []
    for start in range(0, size, width):
        output.extend(resolve(items[start:start + width], raw, convert))
    return tuple(output)
