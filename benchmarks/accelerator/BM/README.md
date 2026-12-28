# Stock badges for matching pottery

A pottery studio displays individual pieces and matching sets in a shop,
two collection views and wholesale quotes. Each listing asks how many
complete packs the studio could supply. Several views can show the same
listing. Looking at an offer never reserves pieces.

## Counts and requests

The eight glazes in order are ash, ink, sand, jade, mist, honey, cloud and
slate. Each glaze has seven forms, listed below as offers 0 through 6.
Each form has two counts. For example, `ash_cup` is ready stock and
`ash_cup_held` is the outstanding reservation count. The 112 fields are
fixed. Negative readings count as zero. Reservations can exceed ready
stock while a firing is pending. Free stock is the nonnegative difference
between ready stock and reservations.

| Offer numbers | Forms in order |
| --- | --- |
| 0–6 | Cup, saucer, mug, dinner plate, side plate, bowl, beaker, each sold separately |
| 7–9 | Cup and saucer, mug and side plate, mug and bowl |
| 10–12 | Dinner plate and beaker, dinner plate with side plate and bowl, side plate and bowl |
| 13 | Cup, saucer and side plate |
| 14 | Dinner plate, side plate, bowl and beaker |
| 15 | Dinner plate, side plate, bowl, cup and saucer |

The field names for the dinner and side plates use `plate` and `side`.
An item number is 64 times the glaze index plus four times the offer
number plus a pack index. Pack indices 0–3 request one, two, four or six
of every included form. All indices start at zero.

Each frame first applies every replacement. The score is the smallest
free count among the required forms divided by pack size, rounded down.
It can stop as soon as any form cannot fill one pack. The displayed badge
is 0 for unavailable, 1 for the last pack, 2 for two or three packs and
3 for four or more. Eight free cups and five free saucers give scores
5, 2, 1 and 0 for offer 7. The resulting badges are 3, 2, 1 and 0.

## Synthetic activity

* A shop day has 36 frames. Two popular glazes receive 70 percent of the
  transaction probability. New orders, shipments, cancellations and kiln
  deliveries usually touch just a few fields. Every ninth frame starting
  with the first refreshes the views without a stock edit. A featured
  glaze overlaps the tea and dinner collections. Quotes repeat 8–16
  displayed items. Each frame has 180–200 requests.
* The adverse stream has 24 market recounts. Each replaces both counts
  for all forms of five to eight glazes. A changing selection of wholesale
  sets and smaller display packs spans all eight glazes. Each frame has
  256–328 requests including quotes.

## Reusing intermediate results

The hand implementation builds a four-badge tuple for each possible free
count up to 24. At 24 even the largest pack size reaches the highest band.
A form can change its tuple only across one of the boundaries 1, 2, 4,
6, 8, 12, 16 or 24. Shipping reserved goods often changes both readings
while leaving the free count unchanged.

Every component of a badge tuple is nondecreasing in free stock. The
tuples therefore form a chain under componentwise comparison. The
lexicographically smallest tuple among a set's forms gives exactly the
four badges of its limiting form, including ties. Shared subsets such as
cup and saucer can be combined once for several offers.

The first frame builds the entire catalog. Later frames check the affected
forms, scanning all 56 for large updates. Only a changed tuple triggers
rebuilding that glaze's 64 badges. A positional lookup returns an immutable
tuple in request order, preserving duplicates. This trades setup and
storage for reuse. A small view or frequent changes across all glazes can
make rebuilding unrequested offers expensive.

A general runtime could propagate changes only when an intermediate
value changes. Moving a monotone display rule through a minimum also
requires knowing that rule is monotone. Dynamic reads need separate care.
If a cup arrives but is already reserved, the badge can stay at zero while
the reservation field becomes relevant. Refreshing the recorded reads
even on equal results ensures a later cancellation reaches the display.

Run `python3 -B check.py` for complete comparisons with fresh scoring on
seeds 1 and 2, a hand-calculated order, changing read paths, all listings,
signed count boundaries and retained answers. Excluding initial setup,
the two shop days changed a glaze's raw counts 32 times each. The badge
tuples changed on 13 and 15 of those occasions. The market streams changed
tuples on 140 of 144 and 155 of 155 occasions. Each count represents one
glaze in one frame, irrespective of how many forms changed.
