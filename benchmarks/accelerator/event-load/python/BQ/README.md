# Time at each signed load

Sort events by start time. An interval ending by the next start is isolated if every earlier interval has cleared. Charge these intervals directly and count the uncovered time as idle. Only the remaining suffix needs a second sort by end time.

Walk both orders together. Before each end, process every start through that time. The running load applies from the previous boundary up to the current one. Equal boundaries consume no time, so temporary loads at ties never enter the result. For horizons up to twice the event count, a difference array combines changes without sorting endpoints.

A table of at most 4,093 slots accumulates durations by load. Each collision saves the displaced pair for a final sort and merge. Even if every load collides, each span creates at most one saved pair. For n events, worst-case time is O(n log(n + 1)) and space is O(n + 1).
