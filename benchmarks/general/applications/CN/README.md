# Platform passenger balance across service shifts

A transit dashboard compares rider entries with boardings over the visible
window. Its input on each refresh is the complete counter log. Each ten-second
interval contributes two unsigned bytes, first the number entering the
platform, then the number boarding a train. Boarding totals arrive when the
doors close. Every byte value from 0 to 255 is valid. A final entry count
without its boarding partner takes effect immediately.

## Result

The seven integers are the byte length, total entries, total boardings,
lowest cumulative balance, first position of that low, highest cumulative
balance and first position of that high. Balance starts at zero and changes
after each counter. A position is the number of bytes processed. The empty
prefix participates, so the first occurrence of zero is at position zero.

For example, the bytes `(2, 1, 3, 5)` give balances 0, 2, 1, 4, -1 and
the reply `(4, 5, 6, -1, 4, 4, 3)`. A negative balance is possible when
the window starts with riders already waiting. These figures describe
changes from the starting level. Actual platform occupancy also requires
the starting headcount.

## Mixed sessions

Each seed generates two synthetic 18-hour service logs. Demand rises most
on the inbound platform in the morning and on the outbound platform in
the evening. Train spacing varies by period, with occasional longer gaps
and a varying number of available places on each train.

The 34 snapshots start with eight growing inbound views, then four revisions
that move late entry counts forward one interval without crossing a train
departure. Eight rolling views each show the latest eight hours. The display
then switches platforms for eight more growing views, followed by a full day
and five rounds of corrections spread across that day. Some growing views
end inside a record. Only the bytes reach the client.

## Scanning and combining

Between nonzero boarding counts, balance can only rise. The scanner sums
entries up to each such count, checks the peak before boarding and the low
afterwards, and includes any trailing entries. Trailing zeros in an entry
run do not move the first peak.

Each fragment is scanned as if its first byte were an entry. If the left
fragment has odd length, the right fragment starts with a boarding in the
combined log. Its totals exchange roles and its prefix balances change sign.
Its minimum therefore becomes the negated maximum, with the same position,
and vice versa. Shift those balances by the left net and positions by the
left length. Strict comparisons preserve the earlier position on ties.
This gives the exact summary of concatenation, hence an associative merge.

## Manual implementation

The dashboard keeps the previous snapshot and summaries of hour-sized
pages. A ten-minute prefix search suggests how to align pages after a
window shift. Only exact equality of the full page permits reuse, so a
repeated or missing prefix cannot change the answer. Every refresh combines
pages in order and replaces the previous cache.

Page slicing, hashing and comparisons still touch bytes. A platform switch
or widespread changes can require a full scan. Dense boarding reports leave
few long runs to sum. Storage is linear in snapshot size, and each merge
uses constant space.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use a
byte-by-byte reference, arbitrary binary data, both merge groupings across
split records, independent sessions and saved replies.
