# Home points for a league standings board

A standings importer receives completed fixtures as fixed-width ASCII
strings. It needs the points to credit to the home club for each row.
The result tuple keeps the original order and includes every repeated row.

Each record has a ten-digit competition number, a two-digit week, a pair
of three-digit club numbers with the home club first, and a result letter.
For example, `0000000001 01 016-001 H` awards club 016 three points for a
home win. A draw marked D awards one point. An away win marked A awards
zero. Postponed games and points deductions fall outside this feed.

## Synthetic fixtures

The seed supplies the competition number. Each division has 16 clubs
playing 15 rounds of eight games and then a return leg with venues
reversed. One club stays fixed while the other 15 rotate. Each club
plays once per week, so the week and home club identify a fixture.
Divisions use disjoint club numbers. Even a partial final division at
8,192 rows needs at most club 560. The result letters are synthetic.

## Batch conversion

The single-row conversion reads the last character. For more than eight
rows, the batch function joins the records and takes every 23rd character,
starting at index 22. Each record contributes exactly one result letter.
ASCII encoding gives one byte per letter. A translation table built during
the call maps those bytes to the numeric point values. Iterating the
translated bytes produces plain integers.

This approach relies on the exact record width and the three legal result
codes. It copies the entire input text and allocates temporary storage
linear in the batch size. Repeated records still cost a full copy. The
scalar path can be preferable when allocation costs dominate. The cutoff
of eight rows is a heuristic to avoid building a table for tiny batches.
