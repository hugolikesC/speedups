# When to index candidate positions

The method transfers well to repeated conjunctions over a fixed, ordered
domain. Valid starts for a masked search, eligible catalog records and legal
translations of a footprint can all be represented as sets of positions.
The full result still preserves request order, including duplicates.

The competitor uses the **highest bit for the first candidate** in both
priority searches. This lets binary conversion consume translated bytes in
source order. A log constraint at offset d shifts its symbol vector left by
d. An initial n-bit mask excludes negative starts. If the earliest survivor
would overrun the text, every later survivor would too. Catalog requirements
use the original field/threshold tuples as local index keys. For a pair of
requirements the competitor first tries up to 16 rows directly.

For floor plans it packs the grid without padding. An offset (x, y) shifts
free cells back by y times the width plus x. Intersecting with a repeated
row mask clears the rightmost x start columns to prevent wrapping. Each
distinct offset gets one aligned vector for the job. Shape intersections
reuse the vectors, including when the two coordinate minima belong to
different cells.

On seeds 1 and 2 the floor jobs used 29 distinct offsets in 168 visits and
27 in 188, respectively. All 44 broad catalog pairs per seed found an
answer in the prefix. Those jobs built no threshold vectors.

**The main risk is building an index whose entries are barely used.** A
new predicate scans the entire source, while a broad query may succeed at
row zero. Conversely, selective pairs can pay for 16 failed attempts before
indexing. Floor setup needs a pass over all offsets and up to one grid-sized
vector per distinct offset. Many unique offsets or early empty intersections
can favor a streaming approach. All tables are local to one call.

Run `python3 -B check.py path/to/trial.py` to compare all ordered integer
answers with independent direct enumeration and exercise boundary cases.
