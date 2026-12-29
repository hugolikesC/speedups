# Reusing two stages when repetition starts late

Suppose an order line contains a rack code and a unit count. The first
function extracts the count and the second computes cartons of twelve.
Both `rack-B 25` and `rack-D 25` need three cartons. Sharing the answer
for 25 can save a calculation even when every order line is different.

Jobs shorter than 32 positions use nested maps. Larger jobs start each
window with both indexes enabled. This prefix produces real answers in
order. Each index stays enabled for the remainder if it recorded at least
two hits in the prefix. If both fall short, nested maps process the
remainder directly. A source hit skips both stages. An intermediate hit
skips only the second one.

A direct stretch ends at the next window boundary, at most 512 positions
from the start of the window. Windows shorten toward the end. The final
window can spend up to an extra one sixty-fourth of the job on indexing.
For a long distinct stream this lets new repetition in the last few
positions trigger reuse. A short run entirely inside a direct stretch
can still be missed.

## Why the answers agree

Each stage uses separate dictionaries for exact integers, strings and
bytes. Other types bypass that index. This keeps booleans and subclasses
separate from integers and prevents text and byte keys from meeting
during collision checks. A dictionary stores a position in the output.
On insertion, setdefault returns the current position. On a hit, it
returns an earlier one whose answer has already been resolved. Output
values themselves need no hashing, comparison or sentinel checks.

Each map consumes a prepared value through finish before asking for the
next input. An unexpectedly short map means a callback raised
StopIteration, which becomes RuntimeError. Indexed calls translate that
exception explicitly. Other callback errors propagate unchanged.

Each stage reserves room for at most one new key per upcoming position
and clears its dictionaries if that would exceed 4096 keys. A reset can
discard useful entries. Prefix processing, type checks and slicing can
cost more than recomputation for cheap callbacks. Output storage grows
with the job, and the indexes and direct slices have bounded entry counts.
