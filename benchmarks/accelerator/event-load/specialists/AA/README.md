# Merging print bank logs

Each controller runs one job at a time. Its starts and finishes are both ordered, even after rounding to ticks. Removing empty jobs leaves at most three ordered runs for each endpoint. Python's adaptive sort merges these runs in linear time using two lists of references to the original jobs.

The sweep credits elapsed time to the previous engine count. It processes every finish at or before the next start, so a handoff frees engines before their replacements enter. A final marker at the horizon closes all remaining jobs and includes trailing idle time.

The banks supply four, two and one engines. Eight counters therefore cover all possible occupancies. A negative job or an increase beyond seven switches to a dictionary. Arbitrary order can require comparison sorting, and dictionary updates assume ordinary hash behavior. Storage grows with job count, independently of the horizon.
