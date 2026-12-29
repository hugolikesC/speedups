"""Choose where to share work from short runs of required evaluations."""


def _kind(value):
    kind = type(value)
    return kind if kind is int or kind is str or kind is bytes else None


def run(prepare, finish, items):
    size = len(items)
    if size < 16:
        result = tuple(map(finish, map(prepare, items)))
        if len(result) != size:
            raise RuntimeError("callback raised StopIteration")
        return result

    sources, stages = {}, {}
    source_type = stage_type = None
    output = []
    start, span = 0, 256
    try:
        while start < size:
            end = min(size, start + span)
            length = end - start
            if len(sources) + length > 4096:
                sources.clear()
                source_type = None
            if len(stages) + length > 4096:
                stages.clear()
                stage_type = None

            # Try both kinds of reuse while computing a short prefix.
            split = min(end, start + min(32, max(4, length // 8)))
            raw_hits = stage_hits = 0
            old_raw, old_stage = len(sources), len(stages)
            for item in items[start:split]:
                if source_type is None:
                    source_type = _kind(item)
                eligible = type(item) is source_type
                if eligible and item in sources:
                    raw_hits += 1
                    output.append(sources[item])
                    continue
                prepared = prepare(item)
                if stage_type is None:
                    stage_type = _kind(prepared)
                if type(prepared) is stage_type:
                    if prepared in stages:
                        stage_hits += 1
                        answer = stages[prepared]
                    else:
                        answer = stages[prepared] = finish(prepared)
                else:
                    answer = finish(prepared)
                if eligible:
                    sources[item] = answer
                output.append(answer)

            # Release a type if a whole probe used only other types there.
            if not raw_hits and len(sources) == old_raw:
                sources.clear()
                source_type = None
            if raw_hits < split - start and not stage_hits and len(stages) == old_stage:
                stages.clear()
                stage_type = None
            tail = items[split:end]
            if not (raw_hits or stage_hits):
                output.extend(map(finish, map(prepare, tail)))
                span = min(2048, 2 * span)
            else:
                span = 512
                # An input hit skips two calls. A prepared hit skips one.
                use_sources = 2 * raw_hits >= stage_hits
                if use_sources:
                    stream, table, kind = tail, sources, source_type
                else:
                    stream, table, kind = map(prepare, tail), stages, stage_type
                for key in stream:
                    if type(key) is kind and key in table:
                        output.append(table[key])
                        continue
                    if use_sources:
                        prepared = prepare(key)
                        if stage_hits and type(prepared) is stage_type:
                            if prepared in stages:
                                answer = stages[prepared]
                            else:
                                answer = stages[prepared] = finish(prepared)
                        else:
                            answer = finish(prepared)
                    else:
                        answer = finish(key)
                    if type(key) is kind:
                        table[key] = answer
                    output.append(answer)

            # map can swallow StopIteration from either callback.
            if len(output) != end:
                raise RuntimeError("callback raised StopIteration")
            start = end
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
