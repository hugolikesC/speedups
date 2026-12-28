# Auditing ordered line wraps after edits

A fixed-width display lays out a sequence of text tokens. A token takes
a nonnegative number of cells. Every time the display fills a line, the
layout records the absolute index of the token that filled it. A reply
contains the final column and the ordered sequence of these indices,
with adjacent copies encoded as pairs of index and count. A repeated
token keeps its original index.

The independent oracle counts line boundaries crossed using cumulative
cell positions. For a repeated token it divides the incoming column plus
the total width of all copies by the display width. This gives the number
of completed lines and the final column even for 2⁶³−1 visits.

The callbacks instead advance one token at a time. Joining concatenates
the two sequences and combines matching runs at their boundary. This is
associative because it encodes the same sequence under either grouping.
The order matters. Tokens and contributions are immutable and unhashable,
and reject comparisons and truth tests.

## Cases

The ordinary case edits a 47-token layout and checks overlapping ranges,
repetitions and clears while a second instance keeps its original text.
It uses seeds 1 and 2.

The adverse case has 132 blocks of three tokens, with a clipped last block.
An interior change moves the incoming column at an untouched right edge
from 17 to 18 on a 19-column display. Its one-cell token must now record a
wrap. Reusing that edge solely by position would lose the event. A separate
one-column pass gives an unchanged empty block and a changed sibling a
shared parent. The sibling must still propagate.

The audit also queues duplicate edits before a query, changes 129 blocks
while retaining a disjoint tail, edits every block, clears pending work
and exercises cache limits with 19 starting columns, 130 repeated positions
and 65 positive repeat counts at one position. It checks both evaluators
against the oracle, including exact types, mutator returns and previously
saved replies after releasing the instances.

## Replay

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py`
with the reviewed sources and assertions enabled. The checked sequences
completed with no mismatch. Counts are public method calls per evaluator.

| Case | Query | Repeat | Replace | Clear | Total |
|---|---:|---:|---:|---:|---:|
| Ordinary | 120 | 96 | 32 | 6 | 254 |
| Adverse | 340 | 398 | 22 | 2 | 762 |

These checks cover modular column updates. They do not exhaust arbitrary
transition graphs. More than 16 starting states can evict summaries at
a busy node. Cycling across many positions may also repeatedly clear the
repetition cache. The audit checks answers across eviction, without
measuring the cost of rebuilding.
