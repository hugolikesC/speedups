"""Ordered two-stage mapping with a lazy index for repeated intermediates."""


def run(prepare, finish, items):
    """Map two pure callbacks over an exact tuple of immutable values."""
    try:
        n = len(items)
        if n < 2:
            return (finish(prepare(items[0])),) if n else ()

        answers = [None] * n
        inputs = {}
        raw_type = None
        raw_room = 4096
        live_type = hot_type = mark_type = None
        remaining, stride = 1, 4

        for i, item in enumerate(items):
            # Each table belongs to one exact type. Values are answer positions.
            t = type(item)
            if t is not raw_type and (t is int or t is str or t is bytes):
                raw_type = t
                raw_table = inputs.get(t)
                if raw_table is None:
                    inputs[t] = raw_table = {}
                raw_find = raw_table.setdefault if raw_room else raw_table.get
            if t is raw_type:
                j = raw_find(item, i)
                if j != i:
                    raw_hit = i
                    answers[i] = answers[j]
                    continue
                if raw_room:
                    raw_room -= 1
                    if not raw_room:
                        raw_find = raw_table.get
                        raw_hit = i
                elif i - raw_hit >= 64:
                    # A full index with no recent hits can start over.
                    inputs.clear()
                    raw_table.clear()
                    inputs[t] = raw_table
                    raw_find = raw_table.setdefault
                    raw_table[item] = i
                    raw_room = 4095

            # Only a nonconsecutive match enables indexed finish lookups.
            key = prepare(item)
            t = type(key)
            if t is not live_type:
                if t is hot_type:
                    if key == hot:
                        answers[i] = answers[hot_i]
                        continue
                elif t is not int and t is not str and t is not bytes:
                    answers[i] = finish(key)
                    continue

                if live_type is None:
                    # Watch one displaced run for increasingly long intervals.
                    if t is mark_type and key == mark:
                        tables = {hot_type: {hot: hot_i}}
                        table = tables.setdefault(t, {})
                        table[key] = mark_i
                        live_type = t
                        find = table.setdefault
                        room = 4094
                        hot = mark = hot_type = mark_type = None
                        answers[i] = answers[mark_i]
                        continue
                    if not remaining:
                        mark_type, mark, mark_i = hot_type, hot, hot_i
                        remaining = stride
                        stride = min(4096, stride * 2)
                    remaining -= 1
                    hot_type, hot, hot_i = t, key, i
                    answers[i] = finish(key)
                    continue

                live_type = t
                table = tables.get(t)
                if table is None:
                    tables[t] = table = {}
                find = table.setdefault if room else table.get

            j = find(key, i)
            if j != i:
                hit = i
                answers[i] = answers[j]
                continue
            if room:
                room -= 1
                if not room:
                    find = table.get
                    hit = i
            elif i - hit >= 64:
                tables = table = find = live_type = None
                hot_type, hot, hot_i = t, key, i
                remaining, stride = 0, 4
            answers[i] = finish(key)
        return tuple(answers)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
