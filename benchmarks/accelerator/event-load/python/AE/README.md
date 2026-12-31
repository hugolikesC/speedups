# Measuring time at each load

An interval adds its weight at the start and removes it at the end. Between consecutive boundary times the running load is constant. The sweep credits that load with the full gap before applying the next change. Tied boundaries contribute no gaps, so their order cannot affect the result. Idle time before and after the events belongs to zero.

For n events, the solver uses a dense change array only when the horizon is at most n. Large batches can combine repeated times in a dictionary. If times diversify, the solver retains a heavily compressed prefix and sorts the remaining boundaries alongside it.

Both dictionaries stop growing near twelve times the bit length of n. Lookups normally cost constant time. Even a full collision scan stays logarithmic. Many distinct loads require a second sort by level, reusing consumed marker space for durations. Overall time is O(n log(n+1)) with linear storage.
