# Auditing saved results for a rotary marking machine

Run `python3 -B audit.py interval.py candidate.py` with paths to the two reviewed modules in that order. The script checks both engines independently against a direct interpreter. A failure stops the run with the trace, engine and operation number.

A command can stamp a code at the current phase, then advance the mechanism or send it home. Phases 0 through 9 cover startup. Phases 10 through 16 repeat. An interval returns its final phase, mark count, sum of marked phases and first and last four marks in order. Each mark records the absolute program position, phase and typed code. Repetitions keep the original position. Concatenation adds the counts and sums and trims the ordered ends, so any grouping produces the same summary.

The interpreter steps each tick and builds the full log for short requests. For huge runs of a marked unit advance it subtracts two prefix sums of phase numbers and computes the two ends by position. It checks that formula against direct replay at eight small counts from every phase. Commands and contributions reject comparison, hashing, truth tests and mutation. The checker opens their fields for exact type and value checks, including the distinction between True and 1. It retains every read reply and checks it again after the trace.

## Test cases

* The ordinary trace edits a 97-command program, revisits local windows and individual commands, and rereads the whole program after clearing caches. Sequential interpretation of duplicate writes supplies the expected final content.
* The adverse trace uses 247 commands at width 17. Silent moves can change the exit phase while returning the same empty contribution. Phases 0, 8 and 16 share a cache slot. The trace edits both sides of a partially rebuilt tree and the clipped final page. Batches touch 24, 25 and 26 of 50 fine blocks around the rebuild threshold. Further reads exceed the interval, repetition, starting state and position cache capacities. Counts reach 2⁶³−1 after a transient of up to ten ticks.

These traces cover one 17-state machine. Huge runs use only marked unit advances. The summary omits individual interior marks beyond its two ends. A rotating set of incoming phases sharing a slot could repeatedly displace useful entries even when all replies remain correct. The checks measure no runtime or cache hit rate.
