# Word layout after a document edit

**Verdict — niche optimization.** Matching pages by their distance from
either end works on local edits. A conventional bounded dictionary saved
at least as many evaluations on every trace when its least-recently-used
(LRU) policy had room for the largest snapshot. Both approaches need stable
immutable pages and recurrence of the same incoming state.

## Transfer and checks

Run `python3 -B independent.py` with Python 3.10+. An immutable page contains
word widths in bytes. Zero forces a line break. Greedy layout inserts one
space between words, starts a new line if the word would overflow, and
carries the occupied width across pages. Each word fits an empty line of
width 1–254. Return the final occupied width and all starting columns in
page order, with byte 255 for each forced break. At width 5, widths 2 then
3 leave 3 columns used, while reversing them leaves 2.

All caches require a pure step with immutable outputs and bounded integer
state and option. A function or option change clears reuse. Identical input
tuple and start can return the prior reply under the same configuration.
Each page hit requires the same page object and equal incoming state.
Induction in scan order then gives the same row and next state as direct
execution, including for duplicates. Mutable settings or hidden offsets
invalidate this reasoning.

The script checks full replies against direct execution and literal string
layout, then checks saved replies after engine disposal. It covers 6,400
ordered pairs of tiny jobs, capacities down to one, duplicate pages,
changes of start, option and function, empty pages and rebuilt inputs.
The two-end implementation also matched the original on all 80 workload
jobs, including its candidate, state, endpoint and boundary counts.

## Work including first use

Each cell gives page evaluations over eight jobs for seeds 137 and 827
respectively. A single number applies to both seeds. Every evaluation
visits 48 input bytes, appends 48 output bytes and freezes them into a row.
The cold scan evaluates 48 pages in all families except overflow, with 65.
There are no whole-reply hits in these traces.

| Edits | Distinct input pages | Direct | Two ends | LRU 64 | FIFO 64 with or without hints |
|---|---:|---:|---:|---:|---:|
| Insert, duplicate and delete | 51 | 398 | 75 / 73 | 68 / 69 | 70 / 69 |
| Shuffle six eight-page sections ending in breaks | 48 | 384 | 368 / 336 | 48 | 48 |
| Shuffle fresh sections without forced breaks | 48 | 384 | 377 / 384 | 179 / 199 | 204 / 247 |
| Reverse each job, break after every page | 48 | 384 | 384 | 48 | 48 |
| Keep 64 pages and replace the last of 65 | 72 | 520 | 72 | 520 | 520 |

Setup is common. Multiply distinct input pages by 48 for retained input
payload bytes. The direct column also counts input page occurrences and
row references appended and then copied to output tuples by each method.
Creating each edited tuple takes linear reference copying. The synthetic
generator, oracle and retained test answers are outside engine counters.

Two ends stores the last input and output plus one more boundary than
pages. For insertions and deletions it wrote 406 boundary slots, tested
seven endpoints, made 384 / 381 candidate probes and 345 state tests.
After a reversal both endpoints differ. The guard skips probing, leaving
all the direct work plus bookkeeping.

Both dictionaries use page identity and incoming state as keys. A lookup
includes making and hashing this pair. Each miss inserts one entry. LRU
also moves each hit to the back. FIFO keeps a ring and maps keys to slots.
The script reports lookups, evictions, cleared entries and peak live slots.
All caches keep the last input and reply for exact repeats. Slots and
boundary references have different sizes. Releasing the old snapshot can
also take linear work.

Overflow exposes a capacity cliff. The next scan evicts each forthcoming
key before reaching it, causing 456 evictions and 520 lookups. Raising
capacity to 65 cuts LRU to 72 calls and FIFO to 264. At 72 both take 72
calls. The two-end advantage here depends on the competing cache budget.

## Improvement tested

Store the last successor slot for each FIFO entry. Try it before allocating
a lookup key, checking both identity and state even after slot recycling.
On failure use the dictionary. Reset a replaced slot's link and learn the
actual successor. This preserves admissions and evictions exactly.

On shuffled sections, dictionary lookups fell from 384 to 83 / 80. This
cost 376 link reads, 328 candidate probes, 301 / 304 state tests and
123 / 120 link writes including initialization. Each slot adds one integer
reference. Reversal saved only six lookups for 376 reads, 328 probes and
418 writes. Overflow saved none and cost 1,032 writes.

Use hints only if avoided key construction and lookup outweigh these extra
operations. Plain LRU is a stronger default for changing adjacency. These
counts establish work avoided in specific operations, with no elapsed-time
claim.
