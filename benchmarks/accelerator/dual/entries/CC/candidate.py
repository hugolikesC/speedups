"""Map eligible keys to completed output positions without inspecting results."""


def _source_type(block):
    kind = type(block[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    if len(block) <= 32:
        return kind
    sample = block[:8] + block[8:-8:16] + block[-8:]
    if all(type(x) is kind for x in sample) and len(set(sample)) < len(sample):
        return kind
    return None


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(finish(prepare(x)) for x in items)

    answers = []
    sources = {}
    source_type = None
    tables = {int: {}, str: {}, bytes: {}}
    try:
        for start in range(0, len(items), 2048):
            block = items[start:start + 2048]
            # Track available slots per miss only when this block might overflow.
            space = 4096 - sum(map(len, tables.values()))
            guarded = space < len(block)
            current = None
            if len(sources) + len(block) > 4096:
                sources.clear()
            active = _source_type(block)
            if active is not None and active is not source_type:
                sources.clear()
                source_type = active

            for pos, item in enumerate(block, start):
                if active is not None and type(item) is active:
                    prior = sources.setdefault(item, pos)
                    if prior != pos:
                        answers.append(answers[prior])
                        continue

                key = prepare(item)
                kind = type(key)
                if kind is not current:
                    if kind is not int and kind is not str and kind is not bytes:
                        answers.append(finish(key))
                        continue
                    current = kind
                    bucket = tables[kind]
                    probe = bucket.get if guarded and not space else bucket.setdefault

                # Earlier indices refer to completed answers. This index is new.
                prior = probe(key, pos)
                if prior != pos:
                    answers.append(answers[prior])
                    continue
                if guarded:
                    if space:
                        space -= 1
                        if not space:
                            probe = bucket.get
                    else:
                        # Clear only on the first genuinely new key at capacity.
                        for table in tables.values():
                            table.clear()
                        bucket[key] = pos
                        probe = bucket.setdefault
                        guarded = False
                answers.append(finish(key))
    except StopIteration as exc:
        raise RuntimeError("pipeline callback raised StopIteration") from exc
    return tuple(answers)
