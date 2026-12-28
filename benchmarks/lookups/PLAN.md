# Development plan for exact range minima

The specification is an immutable tuple of signed integers. Each request
is a tuple of half-open intervals. Return the minimum and its first
absolute index for each interval. Preserve order and duplicates. Return
`(None, None)` for an empty interval and `()` for an empty batch.
For example, the interval `(1, 4)` on `(1, 5, 2, 2)` gives `(2, 2)`.

## Public development profiles

| Profile | Entries | Requests | Typical query pattern |
|---|---:|---:|---|
| short-slices | 16,384 | 96 | Many scattered intervals of 24–60 entries over irregular values |
| weekly-pages | 10,920 | 88 | Repeated daily values and aligned intervals spanning 8–36 weeks |
| broad-ranges | 12,000 | 72 | Three to five long windows, each covering at least one third of the data |
| sliding-trend | 14,336 | 80 | Overlapping windows on a declining staircase with minima near the right edge |
| bookmarked-pages | 4,096 | 72 | Revisited endpoints from a list of 20 mixed with new ranges |
| inspection-zoom | 1,024 | 72 | Two centres per request, each followed from a broad view down to one entry |

Each stream includes a blank batch, an empty interval and a repeated
interval with two equal minima. The sum of interval lengths lies between
100,000 and 5,000,000 per stream. Generation uses a local
`random.Random(seed)` and storage linear in entries and intervals.
Run `python3 -I -B -S -bb check.py` from this directory. The check
validates the exact bounds and compares a search over absolute indices
with a minimum and a bounded first-occurrence lookup. The two printed
digests cover the generated data and reference answers.

## Methods

The five candidates are CB, CC, CD, CE and CF. Whole finds the minimum
directly and uses a bounded `tuple.index` lookup. Basic indexes minima
in blocks of 64. The eighth entry, Control, repeats Whole in development
and uses the application's own specialist in transfer.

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
