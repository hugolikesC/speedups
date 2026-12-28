# Which failure should be checked next?

One failed item suffices to deny approval for a collection.
While it remains unchanged, all other writes can be deferred. The result
still needs to be emitted after every write. This applies to independent
whole-item checks with no observable side effects. It does not preserve
the first error, a failure count or constraints between items.

## Competing approach

`competitor(payload)` keeps the latest uncertain values in a list indexed
by slot. A deque holds each uncertain slot once. Every slot outside the
deque and the known failure passes. Replacing another slot leaves the
failure intact. When it clears, test pending slots until another fails or
the queue empties. This restores the invariant even for an initially
invalid collection.

Try the oldest pending slot first. After repeated failed repairs, try the
newest first instead. This can help when edits sweep repeatedly across
the same slots. Neither ordering always wins. The implementation keeps
deferring after a successful repair. For cheap label checks it maintains
a missing count and one Boolean per slot from the start.

The board rule also uses a width bound. A tab adds zero to seven characters
beyond its original length. Reject lines longer than 56, accept when even
the upper bound fits and expand tabs only in between.

## Checks and counterexamples

Run `python3 -B check.py path/to/trial.py`. The checker compares full Boolean
tuples, including the initial result, and tests saved answers. Each cell
below counts item checks for seeds 1 and 2 respectively, including setup.

| Rule | Eager | Submitted | Competitor |
| --- | ---: | ---: | ---: |
| Board | 298 / 288 | 84 / 87 | 84 / 87 |
| Stock | 262 / 274 | 84 / 84 | 69 / 68 |
| Ink | 409 / 394 | 118 / 115 | 118 / 115 |
| Label | 263 / 265 | 263 / 265 | 263 / 265 |

On the boards, the width bound replaces 655 and 682 tab expansions with
647 and 674 tab counts and no expansions. This is a separate change to
the cost of a check.

With a second failure inserted first among pending edits, the competitor
needs 70 checks versus 102. Inserting it last reverses both counts. In
another stream, distinct writes during the first failure cause the submitted
policy to switch to eager checks. The next failure spans 120 writes to
three slots. The submitted policy checks 134 versions versus 17 here.

**The main limit is a lack of overwrites.** If every write touches a
different slot with a new value of unknown validity, approval requires a
check of each one. Buffering then adds work and may delay a burst of checks
until one repair. Across the job, each version is checked at most once.
The dense list takes space proportional to the collection even when few
slots change. These counts establish no elapsed speedup.
