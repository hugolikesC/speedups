"""Offline byte-splice statistics and transparent callback accounting."""


def _match(document, edge, data, limit, right=False):
    """Count equal edge bytes, comparing only the still undecided range."""
    if not limit:
        return 0
    if right:
        if document[edge - 1] != data[-1]:
            return 0
    elif document[edge] != data[0]:
        return 0
    if limit == 1:
        return 1
    view = memoryview(data)
    matched = 1
    while matched < limit:
        mid = (matched + limit + 1) // 2
        if right:
            fragment = view[-mid:-matched]
            at = edge - mid
        else:
            fragment = view[matched:mid]
            at = edge + matched
        if document.startswith(fragment, at):
            matched = mid
        else:
            limit = mid - 1
    return matched


class _Locality:
    def __init__(self):
        self.previous = None
        self.pairs = self.touching = self.overlapping = 0
        self.gaps = self.largest = self.overlap = self.travel = 0

    def add(self, start, stop, new_stop):
        # Previous output and current input live in the same document.
        if self.previous is not None:
            left, right = self.previous
            gap = max(0, start - right, left - stop)
            shared = max(0, min(stop, right) - max(start, left))
            self.pairs += 1
            self.touching += gap == 0
            self.overlapping += shared > 0
            self.gaps += gap
            self.largest = max(self.largest, gap)
            self.overlap += shared
            self.travel += abs(start - left)
        self.previous = start, new_stop

    def totals(self, prefix):
        return {prefix + "pairs": self.pairs,
                prefix + "touching_pairs": self.touching,
                prefix + "overlap_pairs": self.overlapping,
                prefix + "gap_bytes": self.gaps,
                prefix + "max_gap_bytes": self.largest,
                prefix + "overlap_bytes": self.overlap,
                prefix + "start_travel_bytes": self.travel}


def describe(sample) -> dict[str, int]:
    """Replay the supplied byte edits without calling either callback."""
    initial, _, _, edits = sample
    document = bytearray(initial)
    size = len(document)
    out = dict(initial_bytes=size, min_length=size, peak_length=size,
               whole_rescan_bytes=size, empty_documents=int(size == 0),
               edits=0, empty_edits=0, insertions=0, deletions=0, replacements=0,
               equal_length_replacements=0, growing_replacements=0, shrinking_replacements=0,
               front_edits=0, end_edits=0, whole_edits=0, no_op_edits=0, no_op_rescan_bytes=0,
               inserted_bytes=0, removed_bytes=0, max_inserted_bytes=0, max_removed_bytes=0,
               untouched_prefix_bytes=0, untouched_suffix_bytes=0, shifted_suffix_bytes=0,
               trimmed_prefix_bytes=0, trimmed_suffix_bytes=0,
               changed_old_bytes=0, changed_new_bytes=0, changed_width_bytes=0,
               max_changed_width=0)
    raw, effective = _Locality(), _Locality()
    for start, stop, data in edits:
        removed, inserted = stop - start, len(data)
        out["edits"] += 1
        if removed and inserted:
            out["replacements"] += 1
            out["equal_length_replacements"] += inserted == removed
            out["growing_replacements"] += inserted > removed
            out["shrinking_replacements"] += inserted < removed
        elif inserted:
            out["insertions"] += 1
        elif removed:
            out["deletions"] += 1
        else:
            out["empty_edits"] += 1
        out["front_edits"] += start == 0
        out["end_edits"] += stop == size
        out["whole_edits"] += start == 0 and stop == size
        out["removed_bytes"] += removed
        out["inserted_bytes"] += inserted
        out["max_inserted_bytes"] = max(out["max_inserted_bytes"], inserted)
        out["max_removed_bytes"] = max(out["max_removed_bytes"], removed)
        out["untouched_prefix_bytes"] += start
        out["untouched_suffix_bytes"] += size - stop
        if removed != inserted:
            out["shifted_suffix_bytes"] += size - stop
        raw.add(start, stop, start + inserted)

        # Prefer the prefix in repetitive data. The suffix may not overlap it.
        limit = min(removed, inserted)
        left = _match(document, start, data, limit)
        right = _match(document, stop, data, limit - left, right=True)
        old = removed - left - right
        new = inserted - left - right
        width = max(old, new)
        out["trimmed_prefix_bytes"] += left
        out["trimmed_suffix_bytes"] += right
        out["changed_old_bytes"] += old
        out["changed_new_bytes"] += new
        out["changed_width_bytes"] += width
        out["max_changed_width"] = max(out["max_changed_width"], width)
        if width:
            effective.add(start + left, stop - right, start + inserted - right)
            document[start:stop] = data
            size = len(document)
        else:
            out["no_op_edits"] += 1
            out["no_op_rescan_bytes"] += size
        out["min_length"] = min(out["min_length"], size)
        out["peak_length"] = max(out["peak_length"], size)
        out["empty_documents"] += size == 0
        out["whole_rescan_bytes"] += size

    out.update(final_bytes=size, replies=1 + out["edits"],
               effective_edits=out["edits"] - out["no_op_edits"])
    out.update(raw.totals("raw_"))
    out.update(effective.totals("effective_"))
    return out


def _work():
    return dict(scan_calls=0, scanned_bytes=0, largest_scan_bytes=0,
                empty_scan_calls=0, merge_calls=0)


def _include(total, part):
    for name, amount in part.items():
        if name == "largest_scan_bytes":
            total[name] = max(total[name], amount)
        else:
            total[name] += amount


class _Scan:
    __slots__ = ("callback", "part")
    __hash__ = None

    def __init__(self, callback, part):
        self.callback, self.part = callback, part

    def __call__(self, data):
        n = len(data)
        work = self.part
        work["scan_calls"] += 1
        work["scanned_bytes"] += n
        work["largest_scan_bytes"] = max(work["largest_scan_bytes"], n)
        work["empty_scan_calls"] += n == 0
        return self.callback(data)


class _Merge:
    __slots__ = ("callback", "part")
    __hash__ = None

    def __init__(self, callback, part):
        self.callback, self.part = callback, part

    def __call__(self, a, b):
        self.part["merge_calls"] += 1
        return self.callback(a, b)


def account(make, sample) -> dict[str, int]:
    """Run one factory, one initial value call and one replace per edit."""
    initial, scan, merge, edits = sample
    build, first, updates = _work(), _work(), _work()
    reader, combine = _Scan(scan, build), _Merge(merge, build)
    engine = make(initial, reader, combine)
    reader.part = combine.part = first
    replies = [engine.value()]
    setup = build.copy()
    _include(setup, first)

    out = dict(edits=0, no_scan_edits=0, no_merge_edits=0, no_callback_edits=0,
               peak_edit_scan_calls=0, peak_edit_scanned_bytes=0, peak_edit_merge_calls=0)
    for start, stop, data in edits:
        part = _work()
        reader.part = combine.part = part
        replies.append(engine.replace(start, stop, data))
        _include(updates, part)
        out["edits"] += 1
        out["no_scan_edits"] += part["scan_calls"] == 0
        out["no_merge_edits"] += part["merge_calls"] == 0
        out["no_callback_edits"] += part["scan_calls"] == part["merge_calls"] == 0
        for key in ("scan_calls", "scanned_bytes", "merge_calls"):
            peak = "peak_edit_" + key
            out[peak] = max(out[peak], part[key])

    total = setup.copy()
    _include(total, updates)
    out.update(total)
    for prefix, counts in (("make_", build), ("value_", first),
                           ("setup_", setup), ("edit_", updates)):
        out.update((prefix + key, value) for key, value in counts.items())
    del engine
    out["replies"] = len(replies)
    return out
