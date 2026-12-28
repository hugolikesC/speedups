# Resuming a two-column catalogue

A print layout tool appends prewrapped parts entries to an existing
section. It needs the position for the next line, including the side
of a duplex sheet and the column. Each side has two columns of 54
printable lines. Flow goes down the left column, down the right column,
then to the next side. After the back comes the front of the next sheet.

The cursor is a zero-based position from 0 through 215. The four column
starts are 0, 54, 108 and 162. Each event byte gives the number of lines
to advance, including any explicit spacing. A zero is a nonprinting
index anchor. For example, starting at 52 and appending runs of 3, 0
and 53 lines places the cursor at 108, the top left of the back.

## Workload and calculation

The generator makes 24 independent section additions, each starting
at a sampled cursor. A section contains 600 to 900 entries. Each entry
includes a name, a description and one line of spacing. Some also have
subgroup headings, index anchors or specification lines. The generator
uses short runs, while the table supports every byte from 0 to 255.

Each transition rotates all 216 positions by the event's line count.
Two distinct cursors remain distinct after any shared sequence because
every rotation is reversible. Even a full sheet of lines preserves the
incoming position. No event resets the cursor.

The specialist sums the event bytes starting with the incoming cursor
and takes the remainder modulo the sheet capacity once per history.
This follows from addition modulo 216. It reads every byte and uses
one running total per history, returning all final positions in order.

## Limits and checks

The calculation assumes fixed columns, explicit spacing and permission
to split a run at any line boundary. It does not count absolute pages,
wrap text, keep headings with the following paragraph or accommodate
variable column heights. Those rules can change the advance based on
the incoming cursor.

Run `python3 -B check.py` with Python 3.10 or newer to compare the
specialist with chronological replay on both seeds, every single
transition, shared histories and empty inputs.
