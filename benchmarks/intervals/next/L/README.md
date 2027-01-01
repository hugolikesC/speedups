# Reusing ordered products at known boundaries

`candidate.make(Interval, items, scan, join, identity, width=128, states=1)`
implements `query`, `repeat`, `replace` and `clear` for valid Interval inputs.
It needs immutable data, pure callbacks, associative ordered composition with
a two-sided identity and the scan split law at absolute offsets. A cache hit
requires an unchanged input span and entry state, or the same immutable
operands by object identity. Distinct objects can miss even when equal.

## Where calls disappear

* **Repeated steps.** At one index the next state is a function of the
  current state. For a count larger than the state space, trace new edges
  until a state returns or a known path is reached. Save each state's
  distance and ordered product to one designated state on its cycle.
  Starts reaching that cycle share the same complete turn and its prefixes.
  A request consists of the path to that state, whole turns and a prefix.
  Shorter requests can use binary jumps if they end before that state.
* **Powers.** Square the product of a turn and cache six-bit groups of
  its exponent at their actual positions. Only powers of the same turn
  are regrouped. If squaring a power H returns H itself, every positive
  number of copies of H can be replaced by one. Keep the residual steps.
  With S states a cold long request takes O(S + log count) callback calls.
  Once the path and digit products are cached, a long request needs at
  most ten joins between groups and two more for the path and prefix.
* **Static one-state ranges.** Scan short ranges and those outside the
  previous bounds directly. Use half the supplied block width, at least one.
  Otherwise split at the highest differing bit of the endpoint block
  numbers. Grow a suffix on the left and a prefix on the right. Clearing
  low bits of each distance finds a shorter cached product to extend by
  disjoint blocks. Two cached sides need one join. Even that join can
  be skipped when both objects match the last pair at this cut.
* **One-state full reductions.** Start with coarse leaves covering up to
  eight blocks each. Sparse edits expose finer siblings on demand. Repair
  stops where a node returns its old object. If two consecutive batches fit
  within one width, save both exterior products. For example, after setup
  an edit to positions 319 and 320 at width 16 needs a two-item scan and
  at most two joins. All pending changes stay marked until an edit escapes
  the saved interval and forces tree repair.

The first nonempty edit batch copies the input. Writes run in order and
retire affected walks and static tables. Stateful queries and partial ranges
after a change use the supplied Interval class, which can need another copy.
Clearing drops all indexes and retains current data. For B blocks, the
editable tree takes O(B) slots and static tables can reach O(B log(B+1)).
Each visited index can hold up to 63 jumps per state and up to 637 digit
products plus 64 recent powers per cycle. Separate caches hold at most
4096 runs, 4096 sides and 2048 static replies. Large products can dominate
storage.

## Reproduce

Run from here with Python 3.10+ and a trusted reference module.

```sh
python3 -B check.py path/to/interval.py
```

The check compares 10,467 operations, including every three-state transition
map, ordered affine compositions, duplicate writes, clears, opaque values
and retained replies. It also uses direct scans and short step-by-step
replay. Each row below starts fresh. Triples count scan calls, items passed
to scans and join calls, including setup.

| Stream | Operations | Interval | Candidate |
|---|---:|---:|---:|
| One full query | 1 | 1 / 1024 / 0 | 8 / 1024 / 7 |
| Repeated edits across a boundary and one distant edit | 67 | 128 / 3056 / 317 | 53 / 1404 / 96 |
| Twelve left and twelve right endpoints | 144 | 289 / 11296 / 937 | 34 / 2396 / 174 |
| Same endpoints, first nonzero item | 144 | 289 / 11296 / 937 | 34 / 2396 / 43 |
| Scattered endpoints | 180 | 362 / 13464 / 762 | 428 / 13607 / 578 |
| Scattered edit batches | 121 | 239 / 17280 / 659 | 238 / 17280 / 644 |
| Same edits, first nonzero item | 121 | 239 / 17280 / 659 | 238 / 17280 / 45 |
| One cycle with 31 starting states | 62 | 31 / 31 / 1761 | 31 / 31 / 245 |
| Varied long runs with six symbols | 130 | 111 / 111 / 10628 | 111 / 111 / 3924 |

These counts exclude interpreter overhead and the work within each call.
A single full query pays extra setup. Scattered ranges can read more items,
and dispersed edits leave little reuse. Cheap callbacks can cost less than
maintaining these tables. The counts establish no elapsed-time result.
