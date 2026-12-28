# Which rental reservations should the workshop prepare next?

A regional equipment rental desk tracks 3,000 open reservations at four
depots. A shared board displays the 24 reservations whose preparation
should start earliest. Each reservation keeps its original position as its
ID. All times use working minutes from a fixed planning origin.

The score is preparation time plus expected depot delay minus the pickup
offset. A reservation due in 60 minutes that needs 45 minutes of work and
20 minutes of delay scores 5. One due in 60 minutes with 30 minutes of
work and no delay scores −30. The first ranks higher. Equal scores favor
the smaller ID.

## Traffic

Each seed generates 48 polls. Pickup slots start 30 minutes from the
origin and use 15-minute spacing. Preparation and delay estimates use
five-minute increments, so ties are common. A routine poll draws zero to
seven amendments to pickup times or preparation estimates. Half the draws
favor pickups within four working hours. Repeated IDs in a poll are skipped.
Twice during the stream a depot revises its delay estimate, replacing every
score at that depot.

The input contains only initial scores, the display size and ordered
batches of replacements. Apply each entire batch before returning a tuple
of IDs. Empty polls also require an answer. The reservation set stays fixed.

## Manual implementation

The first request applies its changes and selects the leading IDs with
a reserve of at least eight more when available. Small selections use a
heap, while broad selections use stable sorting. Both start in ID order.

The last retained score and ID define a fixed cutoff. The candidate set
contains exactly the IDs above that score and the IDs tied at that score
up to the cutoff ID. This boundary stays fixed even if the reservation
that established it changes. Each replacement updates the full score list
and adjusts membership as needed.

If at least 24 candidates remain for the rental board, they include the
complete answer. Sort candidates by descending score and ascending ID,
tightening the cutoff if the set exceeds capacity. When all changes stay
strictly below the previous display boundary and the set fits, reuse the
immutable answer. A depleted set triggers a new selection from all scores.
The same rules apply to any requested display size.

The board stores the score list and a candidate set. Processing a batch
requires one pass over its replacements plus any selection or sorting.
Large promotions can temporarily bring most reservations into the set.
Frequent demotions can exhaust the reserve. A display covering nearly all
reservations leaves little work to skip.

Run `python3 -B check.py` here with Python 3.10 or later. The checks compare
every reply with stable full sorting, interleave independent boards and
recheck saved results after both boards are discarded.
