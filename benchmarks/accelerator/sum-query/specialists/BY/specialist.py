"""Exact aggregate charge across eligible warehouse assignments."""

from bisect import bisect_left, bisect_right


def solve(data):
    waves = data["waves"]
    routes = data["routes"]
    carts = data["carts"]
    pickers = data["pickers"]
    if not (waves and routes and carts and pickers):
        return 0

    # Eligibility depends on just these two fields. The other two are linear.
    releases = {}
    needs = set()
    for ready, totes, lines, units in waves:
        group = releases.get(ready)
        if group is None:
            group = releases[ready] = {}
        batch = group.get(totes)
        if batch is None:
            group[totes] = [1, lines, units]
            needs.add(totes)
        else:
            batch[0] += 1
            batch[1] += lines
            batch[2] += units

    # A cart joins the descending sweep at the largest need it can meet.
    sizes = sorted(needs)
    buckets = [[0, 0, 0, 0] for _ in sizes]
    for capacity, travel, load, hire in carts:
        end = bisect_right(sizes, capacity)
        if end:
            bucket = buckets[end - 1]
            bucket[0] += 1
            bucket[1] += travel
            bucket[2] += load
            bucket[3] += hire

    options = {}
    ncarts = travel_sum = load_sum = hire_sum = 0
    for size, (count, travel, load, hire) in zip(reversed(sizes), reversed(buckets)):
        ncarts += count
        travel_sum += travel
        load_sum += load
        hire_sum += hire
        if ncarts:
            options[size] = ncarts, travel_sum, size * load_sum, 10 * hire_sum
    if not options:
        return 0

    # Multiply each picker's times by their own rate before combining shifts.
    shifts = {}
    for shift, rate, per_line, per_unit in pickers:
        crew = shifts.get(shift)
        if crew is None:
            shifts[shift] = [1, rate, rate * per_line, rate * per_unit]
        else:
            crew[0] += 1
            crew[1] += rate
            crew[2] += rate * per_line
            crew[3] += rate * per_unit

    # A route starts contributing strictly before lock, never at lock.
    times = sorted(releases)
    starts = [[0, 0, 0, 0, 0, 0] for _ in times]
    for lock, distance, delay, shift in routes:
        crew = shifts.get(shift)
        if crew is None:
            continue
        end = bisect_left(times, lock)
        if end:
            count, wage, line_cost, unit_cost = crew
            start = starts[end - 1]
            start[0] += count
            start[1] += wage * distance
            start[2] += wage * delay
            start[3] += wage
            start[4] += line_cost
            start[5] += unit_cost

    total = 0
    pairs = distance_cost = delay_cost = wages = lines_cost = units_cost = 0
    for ready, start in zip(reversed(times), reversed(starts)):
        pairs += start[0]
        if not pairs:
            continue
        distance_cost += start[1]
        delay_cost += start[2]
        wages += start[3]
        lines_cost += start[4]
        units_cost += start[5]
        for size, (waves_here, lines, units) in releases[ready].items():
            choice = options.get(size)
            if choice is None:
                continue
            count, travel, loading, fees = choice
            total += waves_here * (
                pairs * fees + distance_cost * travel + wages * loading
                + count * delay_cost
            ) + count * (lines_cost * lines + units_cost * units)
    return total
