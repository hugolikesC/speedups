"""Exact input and path statistics for batches of counted state transitions."""


def _walk(nexts, state, symbol, count, visited):
    """Return the exit state and visits beyond the first to each source."""
    index = {}
    path = []
    while len(path) < count and state not in index:
        index[state] = len(path)
        path.append(state)
        visited.add(state)
        state = nexts[state][symbol]

    revisits = count - len(path)
    if revisits:
        first = index[state]
        period = len(path) - first
        state = path[first + revisits % period]
    return state, revisits


def _shared_prefix(left, right):
    steps = 0
    for (a, n), (b, m) in zip(left, right):
        if a != b:
            break
        steps += min(n, m)
        if n != m:  # In a merged stream the shorter block must end or switch.
            break
    return steps


def describe(sample) -> dict[str, int]:
    """Describe ((nexts, costs), requests) without expanding symbol streams."""
    (nexts, _), requests = sample
    states, symbols = len(nexts), len(nexts[0])
    volume = [0] * symbols
    visited = [set() for _ in range(symbols)]
    inputs = set()
    run_count = zeros = units = over_states = largest = bits = 0
    empty = idle = blocks = longest = revisits = 0
    repeats = start_changes = same_stream = shared = shorter = 0
    changes = [0] * 5
    previous = None

    for request in requests:
        state, runs = request
        run_count += len(runs)
        empty += not runs
        stream = []
        length = 0
        for symbol, count in runs:
            if not count:
                zeros += 1
                continue
            units += count == 1
            over_states += count > states
            largest = max(largest, count)
            bits += count.bit_length()
            length += count
            volume[symbol] += count
            inputs.add((state, symbol, count))
            state, extra = _walk(nexts, state, symbol, count, visited[symbol])
            revisits += extra

            if stream and stream[-1][0] == symbol:
                count += stream.pop()[1]
            stream.append((symbol, count))

        idle += length == 0
        longest = max(longest, length)
        blocks += len(stream)
        if previous is not None:
            old_start, old_runs = previous
            repeats += previous == request
            start_changes += old_start != request[0]
            edits = abs(len(old_runs) - len(runs))
            edits += sum(a != b for a, b in zip(old_runs, runs))
            changes[min(edits, 4)] += 1
            same_stream += old_stream == stream
            shared += _shared_prefix(old_stream, stream)
            shorter += min(old_length, length)
        previous, old_stream, old_length = request, stream, length

    return {
        "states": states,
        "symbols": symbols,
        "table_cells": states * symbols,
        "requests": len(requests),
        "runs": run_count,
        "empty_requests": empty,
        "zero_step_requests": idle,
        "zero_runs": zeros,
        "unit_runs": units,
        "runs_over_states": over_states,
        "max_count": largest,
        "count_bits": bits,
        "steps": sum(volume),
        "max_request_steps": longest,
        "effective_runs": blocks,
        "symbol_switches": blocks - (len(requests) - idle),
        "used_symbols": sum(v > 0 for v in volume),
        "busiest_symbol_steps": max(volume),
        "distinct_starts": len({start for start, _ in requests}),
        "distinct_requests": len(set(requests)),
        "distinct_positive_runs": len({(b, n) for _, b, n in inputs}),
        "distinct_run_inputs": len(inputs),
        "visited_cells": sum(map(len, visited)),
        "within_run_revisits": revisits,
        "adjacent_repeats": repeats,
        "start_changes": start_changes,
        "run_changes_0": changes[0],
        "run_changes_1": changes[1],
        "run_changes_2_3": changes[2] + changes[3],
        "run_changes_4_plus": changes[4],
        "equal_stream_pairs": same_stream,
        "shared_prefix_steps": shared,
        "shorter_stream_steps": shorter,
    }
