# Bounded hints and collision-safe print lookup

A Boolean query can use any matching witness. The competitor keeps 64
untagged slots, selected by the low bits of the source ID. Even if two
producers collide, the current input must pass a complete check before a
hint can answer. This transfers to pure existential tests with stable
rules. Reporting the first rule or preserving callback effects would
require a different algorithm.

The competitor retains both delimiters on watched codes. After a machine
hint misses, it lazily lists machines having the highest required bit and
checks all remaining requirements on each candidate. A zero requirement
already matches any machine.

Print recognition uses eight 256-slot tables. A reference claims the
first five vacant slots addressed by distinct byte positions. Four pixel
flips can disturb at most four positions, so at least one claim still
points to that reference. Check each candidate's full bit distance and
scan every underfilled reference if necessary. This costs fixed table
space plus a potentially linear overflow list.

**The main risk is a change in affinity.** One check uses 64 references
whose eight bytes all repeat their index. Pairwise distances are at
least eight. After 64 events matching reference 0, a single producer
alternates between references 62 and 63 for 64 events. The submitted
switching window has closed. Those misses require 32 × (63 + 64) = 4,064
full-search distance tests. The competitor can identify each candidate
by its low byte, with 64 distance tests after the same 64 failed hints.

The competitor indexes marks from the start, which costs setup on short
or stable streams. Correlated
bytes can force most references into overflow, and colliding producer
IDs can destroy hint locality. Any comparison needs to include both
setup and changing traffic.
