# Development plan for exact top k after edits

A specification is `(initial, k)`. The initial score tuple assigns immutable
IDs by position. Each request replaces a batch of distinct IDs with their
new signed integer scores. Commit the entire batch before returning the k
best IDs as a tuple. Higher scores come first. Smaller IDs win ties. Empty
requests still return the current ranking. For instance, with scores
`(4, 4, 2)` and k = 2, changing ID 2 to 5 yields `(2, 0)`.

## Public development profiles

| Profile | IDs | k | Requests | Update pattern |
|---|---:|---:|---:|---|
| urgent-front | 12,288 | 1 | 96 | Few scattered changes, repeated removal and replacement of a priority leader |
| rank-drift | 4,096 | 32 | 80 | Nearly sorted scores, corrections concentrated around the initial cutoff |
| coarse-ratings | 6,144 | 256 | 72 | Six possible ratings, frequent ties and randomly placed replacements |
| steady-board | 10,240 | 160 | 88 | Empty requests, resends of current values and occasional 256-item refreshes |
| wide-refresh | 2,048 | 1,024 | 64 | Complete replacements in shuffled ID order followed by an empty batch every fourth request |
| season-shift | 8,192 | 768 | 72 | Sparse updates, a sustained burst of 512–1,024 replacements and a quiet final period |

Each synthetic stream has both empty and effective updates and at most
160,000 replacements. Generation uses a local `random.Random(seed)`.
The complete set of samples occupies space linear in the number of IDs,
requests and updates. Run `python3 -I -B -S -bb check.py` from this
directory to validate the bounds and types, replay the scores, check
ordering and count how many IDs outrank each reported cutoff. The two
printed digests cover the generated data and reference answers.

## Methods

The five candidates are AN, AO, AP, AQ and AR. Whole sorts all IDs by
score with stable tie order. Basic uses heap-based selection with the
same order. The eighth entry, Control, repeats Whole in development and
uses the application's own specialist in transfer.

## Selection and prospective transfer

Freeze these profiles before choosing a candidate. Development uses
seeds 346121 and 680213, giving 12 streams. The transfer panel consists
of eleven independently authored applications on seeds 796553 and
503111, giving 22 streams. Each engine receives only its specification
at construction, followed by one request at a time.

Run on one arm64 Mac using GIL-enabled CPython 3.13 and 3.15. For each
stream and interpreter, use one warmup and eight measured rounds with
the eight entries balanced across positions. The complete measurement
includes construction, all requests in order and engine release. Keep
the replies alive through the end of the measurement. Record the time
through the first reply separately. Verify the exact ordered outputs.

Use only the 3.13 development results for selection. For each stream
sort the eight complete durations in integer nanoseconds and add the
fourth and fifth, exactly twice the median. Multiply these twelve sums
for each eligible candidate using integer arithmetic. Choose the lowest
product among the five correct candidates and break exact ties by
alphabetical label. This is equivalent to minimizing the geometric mean
of complete medians while avoiding rounding. Publish the choice before
opening any transfer generator. Carry it unchanged into both interpreters.

Report the geometric mean of the paired Whole-to-method complete median
ratios, sums of medians, and per-stream wins, losses and ties. Report
the other controls too. Keep the development and transfer panels and
the two interpreters separate. The profiles sample selected types of
work on one machine. They establish neither population frequencies nor
a guarantee for future inputs.
