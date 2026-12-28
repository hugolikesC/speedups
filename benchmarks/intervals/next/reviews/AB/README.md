# Checking text previews across interval edits

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with two
reviewed, trusted modules. The script executes both in process. It stops
on the first failure and identifies the stream, evaluator, operation
number and arguments for a failing call.

## Independent answers

A text editor previews the advance of a selection, the sum of its cursor
positions after each glyph, and its first and last three visible glyphs.
Each glyph carries its absolute key position, letter and uppercase flag.
Joining previews shifts every right cursor by the left advance. This makes
order observable even for many changes away from the edges. Control keys
can change the outgoing state while leaving the contribution equal to
the identity, `None`.

The oracle stores raw key codes and walks each requested selection from
scratch with separate caps lock and one-shot shift flags. For repeated
letters it sums an arithmetic progression of cursor positions. Only
the first letter can consume a pending shift. A repeated control changes
the flags according to parity or sets shift. Each visit retains the same
position, including for counts of 2⁶³ − 1.

Both evaluators receive immutable, unhashable keys and nonempty previews
that reject comparisons. Each reply is checked against the oracle with
recursive type checks, including integer versus Boolean fields. The script
also checks mutator returns and rechecks saved answers after later edits
and cache clears.

## Streams and results

| Stream | Keys | Width | States | Query | Repeat | Replace | Clear |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ordinary | 157 | 11 | 4 | 53 | 128 | 5 | 5 |
| Adversarial | 8192 | 8 | 1 | 1107 | 136 | 32 | 2 |

The ordinary stream moves the edges of a selection around shared interiors,
varies the incoming flags, repeats control keys and letters, and revises
keys in batches with duplicate positions.

The adversarial stream queries aligned ranges at nine scales, then issues
530 distinct short queries and 134 maximal repeats at different positions
to exercise cache turnover. After a clear it revisits a 139-key selection
after an outside edit. Eight leaves divide this selection unevenly.
Invalidation rounds a position down while scanning rounds each leaf
boundary up. Editing the two neighbors of each interior boundary separately
can expose a stale parent even when the new leaf alone reads correctly.
Further calls cover consecutive batches, dense edits and both endpoints.

Both evaluators matched all 1,468 operations per engine. All 2,848 saved
answers across the two engines still matched. These finite streams cover
valid calls and two state counts. The previews can coincide for different
interior sequences. The checks give no performance evidence. For example,
an unrelated edit can discard useful repeat entries in the candidate.
