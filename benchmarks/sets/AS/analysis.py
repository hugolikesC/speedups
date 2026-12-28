"""Integer descriptors of a stream of batched score assignments."""


def _snapshot(scores, k):
    # Stable sorting preserves increasing ID order within each score.
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    cutoff = scores[order[k - 1]]
    tied = k < len(scores) and scores[order[k]] == cutoff
    return order[:k], cutoff, tied


def describe(sample) -> dict[str, int]:
    """Summarize ((initial_scores, k), requests) without modifying the sample."""
    (initial, k), requests = sample
    n = len(initial)
    scores = list(initial)
    top, cutoff, tied = _snapshot(scores, k)
    selected = set(top)
    touches = [0] * n
    previous = {}
    stats = {
        "n": n, "k": k, "requests": 0, "updates": 0, "output_ids": 0,
        "empty_batches": 0, "full_batches": 0, "max_batch": 0,
        "changes": 0, "unchanged": 0, "increases": 0, "decreases": 0,
        "abs_score_delta": 0, "no_change_batches": 0,
        "single_change_batches": 0, "max_changes": 0,
        "distinct_ids": 0, "max_updates_per_id": 0, "id_runs": 0,
        "previous_batch_hits": 0, "repeated_batches": 0,
        "selected_changes": 0, "entries": 0, "entry_batches": 0,
        "changed_positions": 0, "same_outputs": 0,
        "cutoff_changes": 0, "boundary_ties": 0,
    }

    for batch in requests:
        size = len(batch)
        stats["requests"] += 1
        stats["updates"] += size
        stats["output_ids"] += k
        stats["empty_batches"] += size == 0
        stats["full_batches"] += size == n
        stats["max_batch"] = max(stats["max_batch"], size)

        # IDs are unique within a batch. Pair order has no semantic effect.
        current = dict(batch)
        stats["repeated_batches"] += size > 0 and current == previous
        changes = 0
        for i, value in batch:
            touches[i] += 1
            stats["id_runs"] += i - 1 not in current
            stats["previous_batch_hits"] += i in previous
            delta = value - scores[i]
            if delta:
                changes += 1
                stats["increases"] += delta > 0
                stats["decreases"] += delta < 0
                stats["abs_score_delta"] += abs(delta)
                stats["selected_changes"] += i in selected
                scores[i] = value
        previous = current
        stats["changes"] += changes
        stats["unchanged"] += size - changes
        stats["no_change_batches"] += changes == 0
        stats["single_change_batches"] += changes == 1
        stats["max_changes"] = max(stats["max_changes"], changes)

        # Compare committed states only, with the initial ranking as predecessor.
        moved = 0
        if changes:
            new_top, new_cutoff, tied = _snapshot(scores, k)
            new_selected = set(new_top)
            entries = len(new_selected - selected)
            moved = sum(a != b for a, b in zip(top, new_top))
            stats["entries"] += entries
            stats["entry_batches"] += entries > 0
            stats["changed_positions"] += moved
            stats["cutoff_changes"] += new_cutoff != cutoff
            top, selected, cutoff = new_top, new_selected, new_cutoff
        stats["same_outputs"] += moved == 0
        stats["boundary_ties"] += tied

    stats["distinct_ids"] = sum(count > 0 for count in touches)
    stats["max_updates_per_id"] = max(touches)
    return stats
