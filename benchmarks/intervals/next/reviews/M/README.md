# Checking a three-level indicator through schedule edits

Run with Python 3.10+ and two trusted source files.

    python3 -B audit.py path/to/interval.py path/to/candidate.py

A controller has a phase and a signal with three levels. Each command maps
the incoming level to a new level. Some commands depend on the phase and
absolute position. A query reports the ending phase and the effect on all
three possible starting levels. Running a command repeatedly keeps its
original position.

The callbacks compose maps in order, returning one immutable object per
map. The oracle instead follows one signal level at a time. For long runs
it stops at a repeated pair of phase and signal level and indexes the
resulting sequence. Both engines face the same ordered operations. The
audit checks types, values, empty identities and mutator returns, then
rechecks every saved reply after clearing. Commands and contributions
reject hashing, comparisons, truth testing and ordinary sequence access.

## Why a stable result can be misleading

A cancel command maps levels 0, 1, 2 to 0, 0, 2. Swapping 0 and 1 before
cancel has no effect on the result. The same swap after cancel changes
the result to 1, 1, 2. Two swaps after cancel restore the old answer,
even though neither swap can be ignored individually.

The audit tries all 27 maps on each side of a stable cancel, then removes
it to expose earlier changes. It also changes the phase inside a page
while preserving its final phase, tests cancellation across pages and
within a split, restores a pending edit, revisits old states, edits across
aligned boundaries and repeats commands up to 2⁶³−1 times.

| Calls per engine | Queries | Repeats | Replacements | Clears | Replies rechecked |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary schedule | 322 | 80 | 82 | 6 | 402 |
| Adversarial cases | 541 | 320 | 366 | 59 | 861 |

Both engines matched the oracle on these 1,776 calls each. Replacement
batches contained 838 ordered writes. A disagreement raises an error and
the process exits unsuccessfully. The cases cover one finite family of
effects. A lost witness can still force repair of many earlier edits.
The audit measures neither execution time nor memory.
