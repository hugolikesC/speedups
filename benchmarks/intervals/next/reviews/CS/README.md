# Checking edits and repeated steps in a production schedule

Run `python3 -B audit.py interval.py candidate.py` with the two reviewed modules.
The audit sends each request to both evaluators and compares each reply with
independent inventory accounting. A mismatch raises an exception and exits
with a nonzero status.

A slot supplies units and changes the production phase. A pickup removes
three units every fourth slot. Repeating a slot keeps its original pickup
schedule. The result includes the outgoing phase, duration, change in
inventory, sum of balances after each visit, lowest and highest balances
including the starting zero, and the final slot, incoming phase and pickup
flag. Joining a right span of length m after a left change of x adds m times
x to the combined sum of balances. Swapping spans can change this sum.

The ordinary schedule uses 139 slots, one phase and width 11. Moving reads
reach a clipped final block. Edits first cluster, then touch both ends of
a recurring 135-slot span. Its 13 relative blocks leave an unpaired child
at multiple levels when repairing the last block.

The adversarial schedule uses 263 slots, 13 phases and width 13. A local
edit can change the phase entering a cached suffix even when the suffix
itself is untouched. Other edits change production while preserving that
phase. The test expands the edit window, stages multiple writes before
rereading, restores an original slot by identity and replaces most of a
span. Repetitions enter a cycle at different points, cross the step cache
limit and revisit the same request after changing its slot.

The oracle records individual balances without using either callback.
For large counts at slot 43, both specified tables reach a five-phase cycle
within three visits. After those visits, the balances at each of the five
positions form an arithmetic progression. Its endpoints give its extrema
and sum. The audit checks this formula against direct visits at lengths
28 through 32 for every initial phase and both tables, then exercises
counts through 2⁶³−1. Items and summaries reject hashing, comparison and
truth testing. The audit checks nested types, mutator returns and saved
replies after subsequent edits and clears.

| Schedule | Queries | Repetitions | Replacements | Clears | Requests per evaluator |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 109 | 36 | 42 | 4 | 191 |
| Adversarial | 41 | 487 | 11 | 3 | 542 |

Both evaluators matched on these cases. All 1,346 saved replies also
matched on rereading. These examples leave long transient paths and
other cycle structures at large counts untested. The ordered inventory
summary can coincide for different movement sequences, so the checks
cannot rule out every possible ordering error.
