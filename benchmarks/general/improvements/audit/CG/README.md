# When a batch uses only a small part of a byte catalog

A print line knows 256 order codes. A batch uses just eight of them.
Ninety-six stations each have a different exception among the other
248 codes. In one configuration the stations skip all eight current
codes. In another they all issue the same command for any given current
code. Across the catalog the station filters are distinct. Within the
batch they yield either 96 empty outputs or 96 identical streams.

## Why the tree misses this case

The improved method groups stations by their active codes. It estimates
the benefit of filtering a branch by counting how many catalog entries
the branch excludes. The initial three branches have 32 stations each.
Every pair of stations has different exceptions. In the inactive case,
any branch containing two or more stations excludes only the eight
common codes. The test for accepting a filter requires more than 256
when multiplying branch size by excluded code count. Even the largest
branch gives exactly 32 × 8 = 256. Smaller branches also fail the test.
In the common-command case the union excludes zero codes.

Consequently the program field and all 96 stations each scan the full
input, even when every station output is empty. The first byte occurs
only once, ruling out a repeated tile. This is a limitation of planning
with catalog frequencies. All checked answers were correct.

## An exact alternative for concentrated jobs

The print demonstration in `audit.py` finds the distinct input bytes
once. For each output it builds a signature containing the sorted
observed codes retained by that field and their corresponding emitted
values. A program can emit 255. Only stations use 255 to skip an order.

Equal signatures agree on deletion and value for every position in
this particular input. Reusing one immutable byte string therefore
preserves order and multiplicity. Empty signatures need no translation.
With K distinct nonempty signatures and N input bytes, this takes one
pass for discovery and K full translations, plus sorting at most 256
codes, constructing signatures, dictionary work and filling every slot.
Only codes present in this job may justify this sharing.

## Checked work counts

A separate diagnostic counts input lengths of translation calls on the
original byte stream. No branch creates a smaller stream in these jobs.
The last column counts visits for support discovery in the demonstration
separately. Each diagnostic also checks all returned bytes and types.

| Job | Input bytes | Direct | Improved | Demonstration | Discovery |
| --- | ---: | ---: | ---: | ---: | ---: |
| Inactive stations | 4,097 | 397,409 | 397,409 | 4,097 | 4,097 |
| Common commands | 4,097 | 397,409 | 397,409 | 8,194 | 4,097 |
| Either with exceptions appended | 4,193 | 406,721 | 406,721 | 406,721 | 4,193 |

Appending the 96 exception codes makes all station signatures distinct.
The demonstration then pays for an extra pass. Translation calls and a
Python set construction have different costs. These counts exclude
table handling, the tile probe, allocation and result writes. They
establish no elapsed speed.

A practical next step is to restrict the existing tree to observed
codes before checking aliases or grouping fields. This keeps its
narrowing strategy for distinct outputs. An upstream decoder that
already records the exact alphabet can supply it without an extra
pass. A sample that misses rare codes cannot justify merging fields.
The same issue arises when exporting event streams by device family
from a catalog covering many families absent from a particular batch.

## Independent checks

Pass the reviewed `trial.py` and `improved.py` as the two arguments to
`audit.py`. A scalar reference checks full tuples against both functions.
The audit enumerates 1,080 print configurations over three distinguished
codes, 625 combinations of parent and RGB equality patterns, and 259
threshold lists including duplicates and both endpoints. Another 24
limit cases include empty inputs, exact and broken repetitions, aliases
across materials and the whole alphabet. Six concentrated jobs check
each batch, its exception suffix and their concatenation separately.
Every output of the concatenation must equal the corresponding two
outputs joined in order. The audit rechecks saved replies for 30 jobs
at the end. The print demonstration faces the same scalar checks
on every print job.
