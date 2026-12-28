# Fitting captions on package labels

A print shop needs a font size for each product caption in a run of labels.
The text has already been shaped in one scalable typeface. The shop measures
a caption's horizontal advance in units of 1/32 em. This model assumes
linear scaling without pixel hinting, tracking changes or font substitution.
Captions with the same advance, template and icon flag require the same
decision, even if the text differs.

## Print requests

Each item is an integer from 0 through 16383. For template `t` from 0 to 7,
icon flag `b` of 0 or 1 and advance `a` from 1 to 1024, the code is
`(2*t + b)*1024 + a - 1`. The flag says whether the product has an icon.
Each template has four settings. Substitute the template number for `N`.

| Field | Meaning | Range |
| --- | --- | --- |
| stockN | Label width in printer dots | 192 to 960 |
| insetN | Margin in dots on each side | 0 to 36 |
| inlineN | Place icons beside the text | 0 or 1 |
| iconN | Reserved dots including the gap | 16 to 80 |

The initial state supplies all 32 settings. A frame replaces its listed
settings before any labels are evaluated. Text gets the stock width less
both margins. Only captions with icons consult the placement switch, and
only inline icons consume the reserved width. An icon on a different line
leaves the caption width unchanged.

For usable width `w`, the raw score is `floor(32*w/a)` dots per em.
The second stage rounds down to the largest supported size among 16, 20,
24, 28, 32, 36, 40 and 48. Zero requests a separate multiline layout.
For example, 300 dots allow a 200-unit caption at size 48. At 201 units
the raw limit is 47 and the printer uses 40. The frame answer includes
every choice in print order, including copies.

An ordinary run combines short batches of 48 recurring catalog designs
with custom captions. Individual stock, inset and icon settings may change
between runs. The adverse stream models a studio proofing new assortments.
After the first frame each proof brings a fresh set of template settings
and independently drawn captions. Different captions may still coincide
in their measured properties.

## Compiling the fit rules

The specialist builds a local table for each distinct usable width.
A supported size `s` fits precisely when `a*s <= 32*w`. Its acceptable
advances therefore end at `min(1024, floor(32*w/s))`. Visit the sizes
from largest to smallest. Each step fills only the newly covered interval
with that size. Every filled entry gets its largest fitting size, and
any unfilled tail gets zero. This constructs a 1024-byte block with at
most eight threshold calculations. The block includes the final rounding
decision, so even a previously unseen caption needs no division at lookup.

The two profiles of each template share a block when their usable widths
agree. Unrelated templates and later frames also share blocks by width.
The first frame and each edited frame resolve all sixteen profiles from
the current settings. Only a change to the ordered blocks requires joining
them into a new 16 KiB table. The item code is exactly the index into this
table. A multiple-index `itemgetter` gathers a fresh tuple of integers
for each frame, preserving order and duplicates. All table construction
and gathering take place inside `special` for the current job.

## Limits and reuse

The table pays for unused advances too. A succession of new widths can
create up to 16 blocks per frame, retained until the job ends. With 48
frames this bounds block contents at 768 KiB, excluding Python object
overhead, joined tables and outputs. Small jobs or sparse, much larger
domains may favor direct evaluation.

A runtime can use this shortcut when it can establish that a set of fields
reduces to an effective parameter and that each possible output has a
known threshold over a bounded integer input. It can share compiled
intervals by that parameter, including across field changes that cancel
out. An explicit rule for the thresholds or a proof from the expression
is necessary. Sampling a few captions cannot establish the fit rule.
For larger domains a runtime could retain the interval ends and search
them instead of materializing all entries.

Run `python3 -B check.py` to compare every answer with fresh evaluation
and an independent fit test. The checks cover two seeds, an example with
hand-computed sizes, conditional field reads and all 16384 item codes
under one configuration spanning the allowed width extremes.
