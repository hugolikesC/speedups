# Duration by signed load

For n intervals, the solver uses a difference array when all endpoints fit in a window of width at most 2n. It shifts that window to start at zero and includes idle time on either side. The window search stops as soon as the spread exceeds the limit.

Otherwise two lists reference the original triples, one sorted by start and one by end. Before removing an ending interval, process every start through that boundary. The previous load owns the elapsed time. Tied endpoints contribute no time between updates, so their transient loads never appear.

Each remainder bucket stores a reference to one partial duration. A different load landing there starts another record and leaves the old one intact. Sorting and combining equal loads recovers every duration. Frequent collisions increase sorting work but never cause probe chains. Worst-case time is O(n log(n + 1)) and space is O(n + 1).
