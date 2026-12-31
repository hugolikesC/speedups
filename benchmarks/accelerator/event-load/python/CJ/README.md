# Time spent at each signed load

When the horizon is at most twice the event count, an array holds the net change at each boundary. Otherwise sort references to nonempty events with nonzero loads by start time. Before the first overlap each event contributes its full width. Subtract those widths from elapsed time to recover idle gaps.

Sort the remaining events by end time as well. Merge the two orders, processing starts first at ties. Before changing the load, credit it with the time since the previous endpoint. Equal endpoints add no duration, so temporary loads disappear. A sentinel at the horizon closes the final span.

A dictionary combines durations with expected constant time per update. At 1,024 keys it saves partial totals and clears, bounding collision costs. Sorting and combining these partials can add work when many levels recur. For n events the worst case takes O(n log(n+1)) time and O(n+1) space.
