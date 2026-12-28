"""Integer descriptors of a sample of static range-minimum requests."""

_WINDOW = 8192


def describe(sample) -> dict[str, int]:
    """Summarize (values, requests) in request order. See README.md for units."""
    values, requests = sample
    n = len(values)
    stats = dict(
        items=n, equal_neighbors=0, descents=0,
        requests=len(requests), empty_requests=0, max_request_size=0,
        intervals=0, total_length=0, max_length=0,
        empty_intervals=0, singletons=0, length_2_8=0, length_9_64=0,
        length_65_512=0, length_513_plus=0, full_intervals=0,
        tied_minima=0, distinct_min_indices=0,
        covered_items=0, request_coverage=0, retained_coverage=0,
        within_request_repeats=0, repeats_8192=0, repeat_length_8192=0,
        repeated_requests=0, retained_intervals=0,
        slots_added=0, slots_removed=0, slots_unchanged=0,
        slots_one_endpoint_changed=0, slots_both_endpoints_changed=0,
        endpoint_movement=0, slot_overlap_length=0,
        adjacent_endpoint_movement=0, adjacent_overlap_length=0,
        edited_nonempty_pairs=0, edits_preserving_min_index=0,
    )
    for i in range(1, n):
        stats["equal_neighbors"] += values[i - 1] == values[i]
        stats["descents"] += values[i - 1] > values[i]

    last_cover = {}
    winners = set()
    recent = {}
    ring = []
    neighbor = None
    previous = ()
    previous_counts = {}
    previous_minima = []

    for step, request in enumerate(requests):
        size = len(request)
        stats["empty_requests"] += size == 0
        stats["max_request_size"] = max(stats["max_request_size"], size)
        if step:
            stats["repeated_requests"] += request == previous
            stats["slots_added"] += max(0, size - len(previous))
            stats["slots_removed"] += max(0, len(previous) - size)

        counts = {}
        minima = []
        for slot, interval in enumerate(request):
            left, right = interval
            length = right - left
            stats["total_length"] += length
            stats["max_length"] = max(stats["max_length"], length)
            stats["full_intervals"] += length == n
            if length == 0:
                stats["empty_intervals"] += 1
            elif length == 1:
                stats["singletons"] += 1
            elif length <= 8:
                stats["length_2_8"] += 1
            elif length <= 64:
                stats["length_9_64"] += 1
            elif length <= 512:
                stats["length_65_512"] += 1
            else:
                stats["length_513_plus"] += 1

            if neighbor is not None:
                a, b = neighbor
                stats["adjacent_endpoint_movement"] += abs(left - a) + abs(right - b)
                stats["adjacent_overlap_length"] += max(0, min(right, b) - max(left, a))
            neighbor = interval

            copies = counts.get(interval, 0)
            stats["within_request_repeats"] += copies > 0
            stats["retained_intervals"] += copies < previous_counts.get(interval, 0)
            counts[interval] = copies + 1

            # Check the inclusive lag boundary before dropping its oldest entry.
            pos = stats["intervals"]
            if interval in recent:
                stats["repeats_8192"] += 1
                stats["repeat_length_8192"] += length
            if pos >= _WINDOW:
                old = ring[pos % _WINDOW]
                if recent[old] == pos - _WINDOW:
                    del recent[old]
                ring[pos % _WINDOW] = interval
            else:
                ring.append(interval)
            recent[interval] = pos
            stats["intervals"] += 1

            # Count each position once per request even for overlapping ranges.
            best = None
            tied = False
            for i in range(left, right):
                last = last_cover.get(i)
                if last != step:
                    stats["request_coverage"] += 1
                    stats["retained_coverage"] += last == step - 1
                    last_cover[i] = step
                if best is None or values[i] < values[best]:
                    best = i
                    tied = False
                elif values[i] == values[best]:
                    tied = True
            if best is not None:
                winners.add(best)
            stats["tied_minima"] += tied
            minima.append(best)

            if slot < len(previous):
                a, b = previous[slot]
                if interval == previous[slot]:
                    stats["slots_unchanged"] += 1
                else:
                    if left == a or right == b:
                        stats["slots_one_endpoint_changed"] += 1
                    else:
                        stats["slots_both_endpoints_changed"] += 1
                    old_best = previous_minima[slot]
                    if best is not None and old_best is not None:
                        stats["edited_nonempty_pairs"] += 1
                        stats["edits_preserving_min_index"] += best == old_best
                stats["endpoint_movement"] += abs(left - a) + abs(right - b)
                stats["slot_overlap_length"] += max(0, min(right, b) - max(left, a))

        previous, previous_counts, previous_minima = request, counts, minima

    stats["covered_items"] = len(last_cover)
    stats["distinct_min_indices"] = len(winners)
    return stats
