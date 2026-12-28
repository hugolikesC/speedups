# Skip verified event runs when the final state still depends on the past

Suppose a 24-column display receives thousands of words of width seven.
Three words fit on one line. From a blank line the final column cycles through
7, 15 and 23. Starting at column 7 puts the same sequence one word ahead.
Even a very long suffix cannot settle the answer for both starts. Once the
starting column is known, a single three-word cycle settles any number of
further full cycles.

This is a use of finite-state cycle detection and exact substring comparison.
The reusable part is `_prefix` in `improved.py`. It needs a deterministic
transition table, byte events, a known initial state and only the final state
as output. Code zero resets to state zero here. For machines without such an
event, remove the last-reset search. A warehouse conveyor controller replaying
repeated schedules of advance, dwell and divert signals is another possible
use. Its state must include every timer and latch that affects the next step.
Skipping transitions would be wrong if the program also had to emit each
diversion or accumulate a charge.

## Find a run, then evaluate its effect

Start after the last reset in the unresolved prefix. Search for the current
64 bytes again at offsets 1 through 64. If there is no match, process 64
events normally. A match at offset p proves that the first 64 + p bytes
repeat a block of length p, including a possible partial copy. Each byte
after the first p equals the byte p places earlier, even with overlap.

Try to double the verified length by comparing the next span with the span
p places earlier. Use a memory view over the original input for the source.
A failed comparison consumes none of the disputed span. Process the verified
part and restart discovery at its end. This permits changes of pattern and
occasional corrections. The search can miss useful runs, which costs work
but cannot change an answer.

For four or more whole copies, record states immediately before applying
the block. If a state recurs at indices i and j, determinism makes the
subsequent path repeat every j − i blocks. Index the recorded path from i
using the remainder of the outstanding block count modulo j − i. Finish
with the exact partial block. Shorter runs use ordinary table lookup.
The dictionary and list live for one run. No input, table or answer is
retained between calls.

## Integrating the shortcut

The original `optimized` method composes a suffix map over every state.
The independent `competitor` uses more specialized certificates. This
implementation keeps those proofs where useful. It can switch to block
evaluation when a certificate fails on an individual history.

* **Stock.** As in `competitor`, a suffix adds its total and clamps between
  its largest suffix sum and 12 plus its smallest, including the empty sum.
  Prepending a move extends the set of sums by one. If the new total meets
  or crosses a bound, even the extreme input reaches that bound and all
  answers agree. Otherwise intersecting the bounds with the new translated
  range gives the same formula again. A reset selects the lower bound.
  After each 128 moves, a short comparison looks for periodicity across
  the cut before committing to forward processing of the prefix. In its
  absence continue backwards. The fast check for opposed pairs also comes
  from `competitor`. A delivery followed by its inverse caps stock at
  12 minus the delivery. Reversing that pair imposes a floor. All these
  intervals contain 3 through 9, so their intersection suffices. If the
  comparison fails, the same aligned slices can verify just the pairs
  following the last reset. Handle a single unpaired initial move directly.
* **Wrapping.** Instead of copying the map of positive columns for each
  word, store one answer per suffix starting on an empty line. Charge
  width plus one per word against capacity 25 to account for spaces.
  When prepending, remove words from the right of the first line until
  it fits. Each word leaves at most once. If k words are excluded, their
  saved answer starting on a blank line is exactly the result. With none
  excluded, subtract one from the occupied capacity. A positive incoming
  column s costs s + 1 extra units in the same calculation.
  The stopping proof follows the rival's suffix map. Prepending width w
  shifts the positive-column map left by w + 1 and fills that many slots
  with the saved blank-line answer. Equal consecutive fills covering 24
  slots prove constancy. Column zero acts like column 24 before any word.
  A hard break selects the last blank-line answer. After 128 unresolved
  words, evaluate the older prefix and charge its actual column.
* **Smoothing.** Rounding preserves order. As in `competitor`, try both
  extreme starts on suffixes of 16, 32 and 64 events shorter than the
  history. Equal results cover every start. If they disagree, apply the
  run algorithm to the entire history after its last reset. No monotonicity
  assumption is made for wrapping.

## Work and limits

The following individual 4,096-event examples have no reset. The stock
pattern is truncated to length. The prefix counts are checked by counting
transition row accesses in the generic evaluator. Other counts follow from
the loop bounds and the persistent distinctions in these patterns.

| Input and start | Rival work | New suffix work | Prefix events | New prefix row accesses |
| --- | --- | --- | ---: | ---: |
| Stock 1, 2, 6 repeated from 12 | 4,096 reverse moves | 128 reverse moves | 3,968 | 8 |
| Width 7 from 0 | 96 map shifts and 4,000 forward steps | 128 words and at most 128 removals | 3,968 | 4 |
| Sensor code 8 from 0 | 224 endpoint steps and 4,096 forward steps | 224 endpoint steps | 4,096 | 6 |

The stock block fixes every level from 0 through 9 and takes 12 to 9.
Two applications and two leftover events suffice for its prefix. The
display has one initial transition before its three-state cycle. The
sensor reaches 6 after five steps and confirms the fixed point on the
sixth. Starting at 15 would reach 9. For each example `direct` and
`strong` process 4,096 events. On an isolated history `optimized` builds
a map for 128 events and still runs 3,968 forward transitions.

These counts exclude work of a different kind. Each new prefix above pays
a last-reset search, a bounded anchor search and six successful comparisons
covering 3,901, 3,903 and 4,031 bytes respectively. Stock also checks the
cut. A job creates 91 stock or 325 wrap table entries only if needed,
or 272 sensor entries upfront. Stock also builds a 256-byte inverse table.
The pair check uses linear temporary bytes for slices and translation.

With S states and q full copies of period p, the cycle loop executes at
most p times min(q, S) transitions plus fewer than p leftover steps. Each
recorded state costs a dictionary insertion and a list append. Space beyond
the tables and output is O(S) for the orbit plus bounded windows, except
for the pair check. Discovery still reads O(n) bytes for n events.
A failed doubling compares at most the length already accepted. Full input
validation can dominate, and total worst-case work remains linear.

A long irregular delivery history followed by 192 events of the stock
pattern above is a concrete loss case. The periodicity test passes across
the cut, sending the irregular prefix to forward replay. Three deliveries
of size three immediately before the pattern would let the rival stop
after 195 reverse steps. Longer periods than the search window and many
short runs also leave little to amortize discovery. There is no general
elapsed-time claim.

## Reproduction

Run `python3 -B check.py ORIGINAL_FILE RIVAL_FILE` with the two reviewed
source files as arguments. The checks compare ordered tuples and exact
element types against `direct` for both visible seeds, exhaustive histories
through length two, reset and cutoff boundaries, altered runs, abrupt phase
changes, mixed opposite pairs and retained results. Additional isolated
prefix checks cover periods around the discovery limit and partial copies.
