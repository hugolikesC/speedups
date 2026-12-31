# Counting theater queues with one sort

The queue orders parties by arrival time, breaking ties by ticket number. Assigning a party to the earliest available booth can only move that earliest availability forward. The call time is the later of arrival and availability, so calls also occur in queue order. Rounding both times down preserves these inequalities. Sorting the positive waits by arrival and then call time therefore orders both event streams.

Two cursors read the same list. Before each call, the arrival cursor admits everyone arriving strictly earlier. Each boundary credits the elapsed time to the previous queue size. Calls precede simultaneous arrivals, preserving half-open waits.

The generator schedules at most 5 × 43 + 4 parties per performance and six people per party. Performances cannot overlap. These bounds limit the histogram to 1,315 entries. For k positive waits, sorting costs O(k log(k + 1)). The method assumes this queue discipline and positive party sizes.
