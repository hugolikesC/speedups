# Live quiz standings

Run `python3 -B check.py` with Python 3.10 or later. Both synthetic feeds use
only the standard library.

```python
from stream import cases

names, frames, writer_factory = cases(1)["quiz-ranked-board"]
writer = writer_factory(names)
for values in frames:
    reply = writer.encode(values)
```

## Two views of a 100-question quiz

Each frame lists the names column first, followed by places and then scores.
The first entry uses `name/001`, `place/001` and `score/001`. Scores count
correct answers.
Place is one plus the number of eligible players with a higher score.
Ties share a place and leave a gap. A player can have zero points and still
hold a place. An absent place is JSON `null`.

**Ranked board** follows 96 players from registration through 100
synchronized rounds. The label suffix identifies a display row. Each
round can move many names between rows. Tied players appear in seat order.
Players who have yet to join appear last.

**Seat updates** follows 64 players during a self-paced quiz. The label
suffix identifies a fixed seat. A proctor receives 140 updates after the
initial view, including individual submissions, name edits, score corrections
and a review hold followed by reinstatement. The held score stays visible
without a place. Provisional places compare raw totals even when players
have attempted different numbers of questions.

## Writing a complete reply

The factory sorts the raw labels once and escapes them with
`json.encoder.encode_basestring_ascii`. The two feeds already arrive in
lexical order. For other orders the writer retains a permutation. Fixed
punctuation and labels alternate with slots for scalar JSON text.

A per-writer dictionary starts with decimal strings for 0 through 100 and
the token for `None`. On a miss it escapes a string or converts an integer.
The table holds at most 102 plus twice the label count. The next miss at
that limit clears the table. Each lookup uses the scalar value as a key,
so a name can move between display rows without needing another escape.

The ranked board retrieves all tokens in order with `operator.itemgetter`,
fills the slots and joins the text once. The seat view compares blocks of
16 fields, rebuilds only changed blocks and joins their bytes. Both return
the previous immutable reply on an exact repeat. Block comparisons cost
work even when a single score update shifts many places. Both paths pay
for assembling a complete response on a change.

## Checks and limits

| Feed and seed | Frames | Scalar slots | Changed slots between replies | Exact repeats | Total bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ranked 1 | 101 | 29,088 | 19,392 / 28,800 | 0 | 630,127 |
| Ranked 2 | 101 | 29,088 | 19,363 / 28,800 | 0 | 625,656 |
| Seat 1 | 141 | 27,072 | 359 / 26,880 | 40 | 592,259 |
| Seat 2 | 141 | 27,072 | 454 / 26,880 | 38 | 585,280 |

Changes exclude the initial frame. Bytes include every full compact ASCII
JSON array of sorted label and value pairs, each followed by one LF. The
counts describe inputs and replies without measuring speed.

The writers assume unique string labels and immutable tuples of plain
strings, `None` or integers from −10¹⁸ through 10¹⁸. Booleans are excluded.
The checker verifies competition places independently and compares exact
bytes with `json.dumps` in forward, reverse and fresh runs. Extra probes
cover escaped labels, lone surrogates, long strings, signed integer limits,
block boundaries, 800 labels, retained replies and token eviction.
