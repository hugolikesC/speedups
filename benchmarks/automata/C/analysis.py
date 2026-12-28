"""Offline structural work estimates and per-stream callback counts."""

from weakref import ref


def _table(transitions, costs):
    """Classify columns without running any document through the machine."""
    reachable = {0}
    todo = [0]
    while todo:
        unseen = set(transitions[todo.pop()]) - reachable
        reachable.update(unseen)
        todo.extend(unseen)

    moves = tuple(zip(*transitions))
    weights = tuple(zip(*costs))
    ranks = [len(set(column)) for column in moves]
    reset = bytes(len({column[s] for s in reachable}) == 1 for column in moves)
    stats = dict(states=len(transitions), reachable_states=len(reachable),
                 transition_columns=len(set(moves)),
                 joint_columns=len(set(zip(moves, weights))),
                 permutation_symbols=ranks.count(len(transitions)),
                 reset_symbols=ranks.count(1),
                 uniform_reset_symbols=sum(r == 1 and len(set(w)) == 1
                                           for r, w in zip(ranks, weights)),
                 reachable_reset_symbols=sum(reset),
                 max_abs_reachable_cost=max(abs(c) for s in reachable for c in costs[s]))
    return stats, reset


def _equal(doc, i, other, j, limit, backward=False):
    """Common edge length up to limit. Backward offsets are exclusive ends."""
    if not limit:
        return 0
    if backward:
        if doc[i - 1] != other[j - 1]:
            return 0
    elif doc[i] != other[j]:
        return 0
    lo = 1
    with memoryview(other) as view:
        while lo < limit:
            mid = (lo + limit + 1) // 2
            if backward:
                at, a, b = i - mid, j - mid, j - lo
            else:
                at, a, b = i + lo, j + lo, j + mid
            # The view may refer to doc itself. Release it before resizing.
            with view[a:b] as piece:
                if doc.startswith(piece, at):
                    lo = mid
                else:
                    limit = mid - 1
    return lo


def _edges(doc, start, stop, data):
    """Longest common prefix, then longest disjoint common suffix."""
    n = len(doc)
    bound = min(n, n + len(data) - (stop - start))
    matched = _equal(doc, start, data, 0, min(len(data), bound - start))
    prefix = start + matched
    if matched == len(data):
        if stop - start == len(data):
            return n, 0
        # The new document continues with the old tail. Repetitions can
        # extend the prefix beyond both submitted spans.
        prefix += _equal(doc, prefix, doc, stop, bound - prefix)
    remaining = bound - prefix
    suffix = min(n - stop, remaining)
    suffix += _equal(doc, stop, data, len(data), remaining - suffix, True)
    return prefix, suffix


def _after_reset(doc, suffix, reset):
    """How many trailing bytes follow the first synchronizing symbol?"""
    n = len(doc)
    for i in range(n - suffix, n - 1, 4096):
        first = doc[i:i + 4096].translate(reset).find(b"\x01")
        if first >= 0:
            return n - i - first - 1
    return 0


def describe(sample) -> dict[str, int]:
    """Describe a valid stream without scanning it through the machine."""
    initial, transitions, costs, edits = sample
    out, reset = _table(transitions, costs)
    doc = bytearray(initial)
    n = len(doc)
    out.update(initial_bytes=n, peak_length=n, whole_rescan_bytes=n,
               empty_documents=int(n == 0), edits=0, empty_edits=0,
               insertions=0, deletions=0, replacements=0, whole_edits=0,
               no_op_edits=0, inserted_bytes=0, removed_bytes=0, shifted_suffix_bytes=0,
               common_prefix_bytes=0, common_suffix_bytes=0,
               changed_old_bytes=0, changed_new_bytes=0,
               suffix_saved_bytes=0, suffix_reuse_edits=0,
               touching_pairs=0, gap_bytes=0, max_gap_bytes=0)
    previous = None
    for start, stop, data in edits:
        removed, inserted = stop - start, len(data)
        out["edits"] += 1
        if removed:
            out["replacements" if inserted else "deletions"] += 1
        else:
            out["insertions" if inserted else "empty_edits"] += 1
        out["whole_edits"] += start == 0 and stop == n
        out["inserted_bytes"] += inserted
        out["removed_bytes"] += removed
        if inserted != removed:
            out["shifted_suffix_bytes"] += n - stop

        if previous is not None:
            a, b = previous
            gap = max(0, start - b, a - stop)
            out["touching_pairs"] += gap == 0
            out["gap_bytes"] += gap
            out["max_gap_bytes"] = max(out["max_gap_bytes"], gap)
        previous = start, start + inserted

        prefix, suffix = _edges(doc, start, stop, data)
        out["common_prefix_bytes"] += prefix
        out["common_suffix_bytes"] += suffix
        out["changed_old_bytes"] += n - prefix - suffix
        if out["reachable_states"] == 1:
            saved = suffix
        elif out["reachable_reset_symbols"]:
            saved = _after_reset(doc, suffix, reset)
        else:
            saved = 0
        out["suffix_saved_bytes"] += saved
        out["suffix_reuse_edits"] += saved > 0
        if prefix == n and removed == inserted:
            out["no_op_edits"] += 1
        else:
            doc[start:stop] = data
            n = len(doc)
        out["changed_new_bytes"] += n - prefix - suffix
        out["peak_length"] = max(out["peak_length"], n)
        out["empty_documents"] += n == 0
        out["whole_rescan_bytes"] += n

    replay = out["whole_rescan_bytes"] - out["common_prefix_bytes"]
    out.update(final_bytes=n, replies=out["edits"] + 1,
               whole_scan_byte_state_upper_bound=out["states"] * out["whole_rescan_bytes"],
               prefix_replay_bytes=replay,
               reset_replay_bytes=replay - out["suffix_saved_bytes"],
               core_replay_bytes=replay - out["common_suffix_bytes"])
    return out


def _blank():
    return dict(scan_calls=0, merge_calls=0, step_calls=0,
                scanned_bytes=0, stepped_bytes=0,
                empty_scan_calls=0, empty_step_calls=0,
                largest_scan_bytes=0, largest_step_bytes=0)


def _include(total, part):
    for key, value in part.items():
        if key.startswith("largest_"):
            total[key] = max(total[key], value)
        else:
            total[key] += value


def _bound(work, states):
    return states * work["scanned_bytes"] + work["stepped_bytes"]


class _Proxy:
    __slots__ = ("callback", "kind", "work", "__weakref__")
    __hash__ = None

    def __init__(self, callback, kind, work):
        self.callback, self.kind, self.work = callback, kind, work

    def __call__(self, *args):
        work, kind = self.work, self.kind
        work[kind + "_calls"] += 1
        if kind != "merge":
            size = len(args[0])
            work["scanned_bytes" if kind == "scan" else "stepped_bytes"] += size
            work["empty_" + kind + "_calls"] += size == 0
            largest = "largest_" + kind + "_bytes"
            work[largest] = max(work[largest], size)
        return self.callback(*args)


def account(make, sample, scan, merge, step) -> dict[str, int]:
    """Count only calls through the three supplied interfaces in one run."""
    initial, transitions, _, edits = sample
    states = len(transitions)
    build, first, updates, release = _blank(), _blank(), _blank(), _blank()
    read = _Proxy(scan, "scan", build)
    join = _Proxy(merge, "merge", build)
    walk = _Proxy(step, "step", build)
    engine = make(initial, read, join, walk, states)
    try:
        watch = ref(engine)
    except TypeError:  # Slotted engines need not support weak references.
        watch = None
    read.work = join.work = walk.work = first
    replies = [engine.value()]
    setup = build.copy()
    _include(setup, first)
    out = dict(states=states, edits=0, no_callback_edits=0,
               peak_edit_scanned_bytes=0, peak_edit_stepped_bytes=0,
               peak_edit_merge_calls=0, peak_edit_byte_state_upper_bound=0)
    for start, stop, data in edits:
        part = _blank()
        read.work = join.work = walk.work = part
        replies.append(engine.replace(start, stop, data))
        _include(updates, part)
        out["edits"] += 1
        if not (part["scan_calls"] or part["step_calls"] or part["merge_calls"]):
            out["no_callback_edits"] += 1
        for key in ("scanned_bytes", "stepped_bytes", "merge_calls"):
            out["peak_edit_" + key] = max(out["peak_edit_" + key], part[key])
        out["peak_edit_byte_state_upper_bound"] = max(
            out["peak_edit_byte_state_upper_bound"], _bound(part, states))

    # Keep every reply alive while dropping our engine and wrapper references.
    probes = ref(read), ref(join), ref(walk)
    read.work = join.work = walk.work = release
    del read, join, walk, engine
    out.update(replies=len(replies), engine_weakref_supported=int(watch is not None),
               engine_released=int(watch is not None and watch() is None),
               wrappers_released=sum(probe() is None for probe in probes))

    total = setup.copy()
    _include(total, updates)
    _include(total, release)
    for prefix, work in (("", total), ("make_", build), ("value_", first),
                         ("setup_", setup), ("edit_", updates), ("release_", release)):
        out.update((prefix + key, value) for key, value in work.items())
        out[prefix + "byte_state_upper_bound"] = _bound(work, states)
        out[prefix + "merge_rows"] = states * work["merge_calls"]
    return out
