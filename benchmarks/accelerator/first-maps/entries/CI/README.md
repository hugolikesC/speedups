# Reading list links for periodical articles

A library turns a reading list of periodical headings into URL slugs. Each
heading gives a journal, a recurring column, a volume and an issue number.
For example, `Paper & Ink: Reader's Shelf (Vol. 12, No. 7)` becomes
`paper-and-ink-readers-shelf-vol-12-no-7`.

The catalog uses printable ASCII bytes with single spaces between words.
Apostrophes, periods, colons, commas and parentheses are editorial punctuation.
The conversion removes them, folds uppercase letters to lowercase, substitutes
hyphens for spaces and spells out each ampersand as `and`. A slug is a readable
part of a link. Different headings can normalize to the same spelling, so a
catalog that needs unique links can retain its record IDs separately.

There are 16 synthetic journals, 64 volumes per journal and eight issues per
volume. An odd step modulo 8192 traverses every issue code once because 8192
is a power of two. The seed selects the starting point, step and column
rotation. The journal, volume and issue number distinguish all rows in a
single traversal.

## A single batch

The scalar function handles one heading at a time. For three or more headings
the batch path can join them with a zero byte. No valid input contains zero.
A translation table built during this call folds case and changes spaces as
the punctuation is removed. Expanding ampersands leaves every zero untouched.
Splitting at zero therefore recovers exactly one result per source heading in
order. Neither the table nor any computed results survive for the next call.

For three or more identical headings, the function converts just one. Other
batches of at least 64 rows use a sample of 64 evenly spaced positions.
If the number of repeated sample
entries times their spacing reaches 16, it converts distinct headings together
and looks up the slug for each original position. This heuristic only decides
whether to build a dictionary. Equality of whole headings determines reuse.

Joining, transforming and splitting copy bytes and temporarily hold a combined
buffer. Small batches can cost more to prepare than to convert directly.
Periodic order can mislead the sample, and a dictionary can add work for
mostly distinct inputs. The checker uses a separate parser for the fields
and compares the batch and single-heading results on both complete catalogs,
permutations, mixed lists, duplicates and boundary sizes.
