# Eight-track MIDI sequencer

A sequencer sends small JSON snapshots to a control display. Both feeds use
the same eight track slots, `T1` through `T8`. Each snapshot carries all
eight current parameters. The music and controller movements are synthetic.

`stream.cases(seed)` returns two entries of the form
`(names, frames, writer_factory)`. Call `writer_factory(names)` once and
`writer.encode(values)` for each snapshot. The reply is immutable ASCII
bytes containing compact JSON pairs in name order and a trailing newline.

## Filter motion

Each track has a triangular oscillator driving its filter control. The feed
covers two bars of 4/4 at 24 clock ticks per quarter note, or 192 snapshots.
Values are seven-bit integers from 0 through 127. The smallest possible
endpoint separation is 81 units and the longest half-cycle takes 72 ticks.
Even after quantization, every track changes on every tick.

The writer prepares the escaped label prefixes and a single table of 128
decimal byte strings. The fixed eight-track layout lets it unpack a tuple,
look up each number and join the pieces in one pass. The supplied track
order is already sorted. For other orders the writer prepares a permutation
at construction. It retains no prior controller readings.

## Drum triggers

At each sixteenth note, a 1 marks a new hit and a 0 marks no new hit.
The eight tracks carry kick, snare, closed hat, open hat, clap, rim, tom and
shaker. Two intro bars and two four-bar phrases give 160 snapshots. The
pattern includes variations and fills. The two test seeds produce 12 and 13
distinct masks respectively.

The trigger writer uses the same layout with just two number tokens. It
renders a mask on first use and keeps its complete reply in a dictionary
keyed by the input tuple. Eight binary fields limit the table to 256 entries.
Retained bytes grow with label length and the number of distinct masks.
This bound depends on the binary schema. Velocity and held-note duration
are outside this feed.

## Contract and checks

Both writers trust exactly eight distinct fixed string labels of at most
2,048 code points and an eight-element tuple of plain integers within the
specified range. They omit input validation. Each writer has its own state.

Run `python3 -B -bb check.py` with Python 3.10 or newer. It compares the
complete output with `json.dumps` for seeds 1 and 2, including replay with
fresh tuples, separate writers and reversed input order. Additional checks
cover all 256 trigger masks, every control value in every lane, escaped
labels and pairs of distinct names with the same JSON escape sequence.
