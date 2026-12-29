"""Reuse earlier output positions and bypass lookups on cold stretches."""


def _eligible(t):
    return t is int or t is str or t is bytes


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result

    # Tables hold positions, so answers need no sentinel or value inspection.
    sources, prepared = {}, {}
    source_type = value_type = None
    last_item = last_value = None
    source_pos = value_pos = 0
    output = []
    append = output.append
    use_source = use_value = True
    start, gap = 0, 64
    try:
        while start < n:
            both = use_source and use_value
            end = min(start + (32 if both else 512), n)
            width = end - start
            room = 4096 - width
            if use_source and len(sources) > room:
                sources.clear()
                source_type = last_item = None
            if use_value and len(prepared) > room:
                prepared.clear()
                value_type = last_value = None

            source_hits = value_hits = 0
            block = items[start:end]
            if not use_source:
                block = map(prepare, block)
            for pos, item in enumerate(block, start):
                if use_source:
                    kind = type(item)
                    if kind is source_type:
                        if item != last_item:
                            # Reserve the current position only on a miss.
                            last_item = item
                            source_pos = sources.setdefault(item, pos)
                        if source_pos < pos:
                            append(output[source_pos])
                            source_hits += 1
                            continue
                    elif _eligible(kind):
                        sources.clear()
                        source_type, last_item = kind, item
                        source_pos = sources[item] = pos
                    value = prepare(item)
                else:
                    value = item

                if use_value:
                    kind = type(value)
                    if kind is value_type:
                        if value != last_value:
                            last_value = value
                            value_pos = prepared.setdefault(value, pos)
                        if value_pos < pos:
                            append(output[value_pos])
                            value_hits += 1
                            continue
                    elif _eligible(kind):
                        # Avoid even comparing text with bytes on collisions.
                        prepared.clear()
                        value_type, last_value = kind, value
                        value_pos = prepared[value] = pos
                append(finish(value))

            if len(output) != end:
                raise RuntimeError("callback raised StopIteration")
            if end == n:
                break
            start = end
            use_source = use_value = True
            # A source hit bypassed the second stage entirely.
            raw_helped = source_hits * 8 >= width
            value_helped = value_hits * 8 >= max(1, width - source_hits)
            if not raw_helped and not value_helped:
                # Resolve a growing stretch directly, then try both tiers again.
                end = min(start + gap, n)
                output.extend(map(finish, map(prepare, items[start:end])))
                if len(output) != end:
                    raise RuntimeError("callback raised StopIteration")
                gap = min(gap * 2, 1024)
                start = end
            else:
                gap = 64
                if both:
                    use_source = raw_helped
                    use_value = value_helped
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
