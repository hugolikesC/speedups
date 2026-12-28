# Replaying equal frames and grouping duplicate keys

The job pays for all decisions inside `run`. If the first two frames agree,
a tuple count checks whether every frame has exactly the same updates and
ordered items. Applying identical absolute replacements again leaves the
same state. One calculation therefore supplies every reply. A single frame
takes this same path without the comparison.

For one calculation, a repeated first key or a duplicate among the first
16 positions triggers grouping. Otherwise the code maps the two callbacks
directly. A uniform row needs just one final value, or only the positions
0 through k minus one when ranked. For example, take the row (9, 3, 9, 5)
repeated 16 times, with eight identical frames and k equal to zero. A fresh
loop processes 512 positions. Grouping calls each stage three times and
constructs one 64-position reply. Comparing the frames and filling the
reply still cost work.

## Reuse inside a changing job

A dictionary stores final values by item. A new row uses dictionary
insertion order to enumerate the distinct keys. After evaluating missing
keys, `itemgetter` looks up the original sequence in the dictionary and
returns a tuple containing every duplicate. This works with negative and
large integer keys. Single-key rows use tuple repetition.

The first batch of replacements sets up the initial state. A scan of
later batch lengths determines whether partial edits occur. For whole
state replacements alone, any effective edit clears the table. For
partial edits, each watched evaluation records its key under every field
it reads. A field change removes that field's set of subscribers. The
processor applies all replacements before recalculating affected keys
in an unchanged row or discarding their cached entries otherwise.

If none of a key's observed fields changed, deterministic execution will
repeat the same reads and return the same value. A changed branch may
leave an extra subscription that causes a redundant evaluation. Each
new evaluation records its reads even if the final value stays equal.
Equal rows with no changed final values can share the previous immutable
reply. All state is local to one job.

## Ranking and limits

For one winner the first occurrence of the maximum wins. For a small k,
if enough positions share the maximum, successive searches pick its first
k occurrences. The searched spans never overlap. Other rankings use a
stable descending sort of positions.

With ordinary hash costs, grouping and expansion take linear work in
row length. Sorting n positions takes O(n log n) in the worst case.
Field updates visit the subscribers they remove. Each such entry came
from a prior read. Besides inputs and replies, space covers the field
state, distinct cached keys, outstanding subscriptions, a temporary
slice of frame references and the current row's working data.

A unique prefix followed by many repeats can fool the grouping test.
One repeated key among otherwise distinct keys can trigger an unnecessary
table. Scattered fresh keys, many conditional reads, colliding integer
hashes and frequent edits can all make a direct loop preferable.
