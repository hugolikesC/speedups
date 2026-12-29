# Index intermediate values after a separated repeat

`run(prepare, finish, items)` evaluates a pure two-stage map in order.
For example, a shop can extract the wood type from tickets such as
`oak:1`, `oak:2`, `birch:3`, `oak:4` and print uppercase shelf labels.
The tickets are distinct. The required labels are OAK, OAK, BIRCH, OAK.

## Two keys before a table

The loop always runs `prepare`. It remembers the most recent eligible
intermediate and answer. A consecutive match can immediately reuse that
answer. A second key marks an earlier position in the output. Its
observation interval starts at four positions and doubles up to 4,096
when renewed. This lets a single saved key detect longer cycles without
saving the full history.

In the example, the fourth ticket matches the earlier oak after birch.
That separated match supplies its answer and seeds a dictionary with
the two known results if more work remains. On a hit, the indexed loop
checks the exact type, looks up the key and appends the answer. Only
misses need to check table growth.

The table retires on a type change, on a miss at 4,096 keys or when a
group of new keys arrives without any hits. The group size is twice the
observed recurrence distance, with a minimum of 16. Processing then
resumes with the two-key strategy. All state belongs to one call.

## Correctness and limits

Only exact integers, strings and bytes can enter either reuse path.
Each dictionary contains one exact type, so text and bytes never meet
in a comparison. Unhashable or otherwise ineligible intermediates go
straight to `finish`. Answers are stored as values and never tested for
truth or equality. A dictionary miss handler surrounds only the lookup.
Callback errors propagate, with StopIteration converted to RuntimeError.
No later input starts before the current answer is resolved.

Apart from the output, retained storage is bounded by 4,096 keys and
their answers. The method can miss repeats that skip the saved key.
Mixed types, long unique stretches, expensive comparisons and cheap
finishing work can make the checks cost more than they save.

Run `python3 -B -S -bb check.py` to check output types, call order,
type changes, collisions and exceptional cases.
