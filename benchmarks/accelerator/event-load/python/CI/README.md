# Counting time at signed load levels

An interval adds its load at the start and subtracts it at the end. When the horizon is at most three times the event count, a list combines changes at each timestamp. Longer timelines start with all contributions at zero and sort only interior changes.

The sweep charges each elapsed span to the load before the next change. Tied changes have no time between them. A final marker closes the last span, including any idle time. All arithmetic uses integers.

Each observed load selects a slot by its remainder modulo the table width. Consecutive levels fit without collisions up to that width, even across zero. Each slot keeps its first exact key. Conflicting levels always go to a separate list for sorting and summation. Widely spaced loads can force this extra sort.

Both tables have linear size or smaller. Even with all levels colliding, worst-case time is O(n log(n+1)) for n events.
