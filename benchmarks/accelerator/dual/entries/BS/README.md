# Reusing inputs and intermediate values independently

A track list can contain both `65 Chimes` and `65 Waves`. Reading the
duration yields the integer 65 for both, and formatting it gives `1:05`.
A repeated track can reuse the complete answer. A different track of the
same length can reuse just the formatting. The implementation makes these
decisions separately and returns one result per position in the original
order.

## Two places for each hash slot

Each stage has a table for the current job. The first maps inputs to final
answers. The second maps prepared values to final answers. A hash selects
one slot with a front entry and a spare entry. A spare hit moves the entry
to the front. A miss pushes the front entry back and replaces the older
spare. The odd number of slots avoids concentrating integer keys spaced by
powers of two.

Only exact integers, strings and bytes enter either table. Every hit
requires the same exact type and then equal values. This order avoids
comparing text with bytes and keeps booleans separate from integers.
All other keys bypass that stage's table. The internal entry wraps its
answer, so even an unhashable result or a false value needs no inspection.

## Deciding when to look

Jobs shorter than 16 positions run directly. Larger jobs start with both
tables active. In blocks of 4 to 32 positions, a stage that saves fewer
than one call in eight opportunities skips lookups for the next three
blocks. An input hit removes the opportunity to check the prepared value.
The tables survive these pauses and are discarded at the end of the job.

When both tables pause, nested maps still finish each item before starting
the next. A short result signals callback StopIteration and raises
RuntimeError. The lookup loop converts that exception explicitly. Other
callback errors propagate immediately.

Each table holds at most 4,094 keys and their answers. Temporary slices
are bounded, and the reply grows with the input. Cheap callbacks, frequent
changes of keys or many values competing for one slot can make lookups
cost more than they save. A burst of repetition can also end before a
paused stage resumes.
