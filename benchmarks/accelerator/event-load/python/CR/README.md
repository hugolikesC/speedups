# Counting time at each signed load

Each event adds its load at the start and subtracts it at the end. Between consecutive boundaries the sum stays constant. Credit that gap to the current load before applying the next change. Equal times create no gap, so the order of simultaneous changes is immaterial. Uncovered time contributes to zero.

One or two events use interval arithmetic. Repeated ranges and ordered disjoint events take verified shortcuts. Compact windows use at most 2n + 1 difference entries for n events. Elsewhere a bounded dictionary combines changes. At capacity, the solver sorts them with remaining markers, reusing each remaining input triple as its start marker. Partial duration tables merge by load after sorting.

Dictionary operations take expected constant time. Fixed size limits bound collision costs even with narrow integer hashes. Worst-case time is O(n log(n+1)) and space is O(n+1). An unsuccessful shortcut can add a scan.
