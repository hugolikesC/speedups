# A bad ending after a full table

The shortest document has two empty tables. A spaced example reverses their
order, escapes letters in both names and includes negative zero in every
column. Another puts a minus sign at byte offset 4095 so a reader using
4096-byte blocks must carry the sign into the next block.

The full red table contains 16,383 indexed rows and a final row with both
integer limits. Four variants preserve the prefix through the third field
of that last row. One supplies a 257-digit negative integer. Another adds
one row beyond capacity. Both are legal JSON and violate the table rules.
The other two insert a leading zero or omit the closing array bracket.

The checker verifies decoded values and types, locates each fault and
confirms that one local repair restores the full table.
