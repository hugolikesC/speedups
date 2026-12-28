# Sorting library returns by shelving zone

A returns desk sends each book to the cart for its shelving zone. Two
catalogue exports use different letter case. A shelf location such as
`f03-04-12` means zone F, bay 03, shelf 04, slot 12. The desk needs one
uppercase cart letter for each scan, in order, including repeated scans.

The synthetic catalogue has 16 zones A through P, 64 bays per zone, eight
shelves per bay and 64 slots per shelf. Each identifier occupies exactly
nine printable ASCII characters. The generator walks the 524,288 possible
positions with an odd stride determined by the seed. Since the capacity is
a power of two, the walk visits every position before repeating. Changing
case preserves the identity of each distinct location.

The single-record operation uppercases the first character. The batch
operation joins the records, takes every ninth character starting at zero,
then uppercases the extracted letters together. Each ASCII letter produces
exactly one output character. Converting that string to a tuple gives the
same cart sequence, including an empty tuple for an empty batch.

This approach uses built-in string operations and requires no lookup table.
It copies the full labels into temporary storage even though only their
first letters matter. That can cost more than direct indexing on a small
batch or when memory is tight. Variable-width shelf marks would break
the stride, so those need individual extraction.
