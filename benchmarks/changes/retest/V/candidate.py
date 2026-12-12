"""Fixed last-read validation with live dictionary views. Python 3.10+."""


def run(evaluate, initial, frames):
    """Yield a fresh list after each edit under the changes benchmark contract."""
    state = initial.copy()
    present = state.items()
    # A missing read must also be an item of state for the subset test.
    lookup = state.setdefault
    cache = {}
    hit = cache.get
    prior = layout = None

    def read(key):
        value = lookup(key)
        trace[key] = value
        return value

    for delta, requests in frames:
        state.update(delta)
        out = []
        if prior == requests:
            # Every slot was valid at the end of the preceding frame.
            # Duplicate IDs share a mutable entry, including its live view.
            if layout is None:
                layout = [cache[q] for q in requests]
            if not delta:
                yield [entry[0] for entry in layout]
                continue
            if len(delta) == 1:
                key = next(iter(delta))
                current = delta[key]
                for entry in layout:
                    trace = entry[2]
                    if key in trace and trace[key] != current:
                        trace.clear()
                        entry[0] = evaluate(entry[3], read)
                    out.append(entry[0])
                yield out
                continue
            for entry in layout:
                if not entry[1] <= present:
                    trace = entry[2]
                    trace.clear()
                    entry[0] = evaluate(entry[3], read)
                out.append(entry[0])
        else:
            # Some IDs may have skipped edits. Check their entire last trace.
            prior, layout = requests.copy(), None
            for q in requests:
                entry = hit(q)
                if entry is None:
                    trace = {}
                    value = evaluate(q, read)
                    cache[q] = [value, trace.items(), trace, q]
                elif entry[1] <= present:
                    value = entry[0]
                else:
                    trace = entry[2]
                    trace.clear()
                    value = entry[0] = evaluate(q, read)
                out.append(value)
        yield out
