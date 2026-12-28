# Choosing eight pieces for a pottery packing bench

A studio wants the next eight positions to review on a rack of handmade
pieces. Pieces from one kiln lot share an inspection grade. Each occurrence
is a separate physical piece, even when several positions bear the same
lot number. The ordinary stream follows one studio through sales, intake,
regrading and changes to its sales terms. The adverse stream rotates guest
sellers through the rack. Each brings a new list and a complete terms sheet.

## What the board ranks

A lot number is eight times the form number plus a tray number, both from
0 through 7. The eight forms are cup, mug, bowl, plate, serving bowl, jug,
vase and platter. The sheet has 115 integer fields. An underscore followed
by a number denotes a lot for `grade` and a form for the other numbered
fields.

* Grade 0 is a hold. It scores −1 without reading a price.
* Grade 1 is first quality. If `accept` is 1, use the `gallery` price,
  `gallery_bp` commission and `box` cost. Otherwise use the `studio`
  price, `studio_bp` fee and `wrap` cost.
* Grade 2 is a cosmetic second. It uses the `second` price, `market_bp`
  fee and `wrap` cost regardless of gallery acceptance.

Prices and packing costs are 0 to 100,000 cents. The three fees are
0 to 10,000 basis points. Round the fee on the selling price to cents,
with halves rounded up. Subtract the fee and packing, flooring proceeds
at zero. Holds get priority 0. All other pieces get priority 1 plus one
point per full five dollars of proceeds, capped at 16.

Apply replacements before each ranking, including the first. Higher
priority wins, then earlier position. For example, proceeds of 1,100
and 1,200 cents both give priority 3, so the earlier piece wins even
when it earns less. If fewer than eight pieces are eligible, the remaining
positions flag holds for review. The result for each frame is eight
zero-based positions.

## A small table for the rest of the calculation

After the grade lookup, all remaining work depends on the form, grade
and rates. The specialist maps each lot to `3 * form + grade`. A second
table maps that code to priority. The hold slots stay zero. Initially the
specialist fills the two earning slots for each form. A grade change only
redirects one lot. A local rate change refreshes both slots for that form.
A commission change refreshes all forms. An eight-bit mask combines these
requests so each affected form is evaluated once per frame.

All rates are stored even while unused. If the gallery price changes
during a closure, the next reopening uses that price. Every untouched
slot retains exactly the inputs on which it depended. This maintains the
same priorities as fresh evaluation after any valid sequence of changes.

Byte translation composes the two tables and maps the entire current
queue. Searching the resulting bytes from priority 16 down through 0
enumerates positions in increasing order within each band. Stopping at
eight therefore gives the same choices as a full stable sort. No prior
position is reused after pieces move.

## Transfer and limits

A runtime can share the remainder of a computation when a stage exposes
an exact intermediate key and the remaining inputs are tracked. Here a
form and grade suffice. Inferring that two channels are interchangeable
from an equal price would be unsafe because later changes can affect
only one channel.

The ranking step also transfers to opaque calculations. Once every
distinct item has a valid current result, a runtime with byte-sized item
IDs can sort the distinct results and map them to consecutive byte codes.
This preserves ties and order even for signed scores. Translation and
search then work exactly as above. Building that mapping costs a sort
of its own, so it is most attractive for long queues with few bands.

The specialist prepares tables even for absent forms. It may refresh
unused prices, translates every position and can scan the queue up to
17 times. These choices suit small category sets. A large or open-ended
domain may favor sparse lookup and a different ranking method.

Run `python3 -B check.py` with Python 3.10 or newer. The check covers two
seeds, all four read paths, a hand-calculated queue, rounding boundaries
and independent full rankings. It reports positions, replacements and
the number of price cells scheduled by the update rule. These counts
exclude table composition and selection and do not measure elapsed time.
