# Pantry bowl recipe shortlist

A meal planner shows the eight recipes that would make the most complete
portions for a table of four. Each card is an independent option. A pinned
recipe can also appear in the main list. Both positions count, with earlier
positions winning ties.

## Data and calculation

The pantry holds nonnegative whole grams. Each recipe selects one ingredient
from each of four groups of six in the portion table. The recipe's integer
stores those selections as four set bits. Bits 0 through 5 choose the grain,
6 through 11 the main topping, 12 through 17 the vegetable and 18 through
23 the dressing or spread. The weights are synthetic serving sizes.

For each selected ingredient with g grams in stock and u grams per portion,
the available hundredths of a portion are floor(100g / u). The smallest
amount limits the recipe. Reaching zero permits an early return. A second
step drops fractional portions and caps the displayed value at four.
Every frame applies all inventory replacements before ranking its cards.

The ordinary session visits four saved collections. Most cards in each
share a featured grain. The shopper tries setting aside three scoops for
another dish, cancels that reservation, adjusts a side ingredient, restocks
the grain and pins another card. Each collection gives eight frames. The
adverse session has 30 fresh discovery pages for a smaller pantry. After
the first page, four to nine ingredient balances change or are reconfirmed
at a time. Reordering the cards also changes the meaning of every position.

## Reuse at the display threshold

The displayed value is exactly the minimum of the individual whole-portion
counts capped at four. Integer division and this cap both preserve order.
For instance, 150 and 224 grams of rice give different fractional yields
but both supply two whole 75-gram portions. At 225 grams the third portion
becomes possible.

The specialist groups ingredients by the whole portions they supply. For
each threshold from four down to one it forms a bit mask of ingredients
below that threshold. A recipe passes precisely when its bits and the mask
have no overlap. If a required group is entirely blocked, no card passes.
A change within one whole-portion band leaves all four masks intact.

For the current ordered collection the specialist caches the first eight
passing positions by exact mask. A new item order clears the cache.
Threshold zero admits every card. At each lower threshold it appends only
positions that failed the preceding harder test, preserving their order.
If a ninth position passes a threshold, eight earlier cards already meet
or exceed that score. Higher-scoring cards anywhere in the list were
handled at earlier thresholds. Thus the first eight passing positions
suffice even when the best cards occur late. Searching stops when the
shortlist is full.

## Transfer and limits

A runtime could move a monotone display transformation through a minimum,
then share the transformed inputs across all consumers. With bounded
ordered outputs, each threshold can be cached independently. This also
applies to a list of furniture kits limited by stocks of shared parts.
It requires independent previews, exact thresholds and a known tie rule.

On unchanged lists in the first ordinary example, 2928 card positions
mentioned an edited ingredient across successive frames. Only 841 raw
scores and 376 displayed values changed. These are data counts. The
specialist still builds its tables, compares collections, updates masks
and scans for missing threshold lists. A new order with few passing cards
can require four full scans. Larger output ranges or shared consumption
across recipes would require a different strategy.

Run `python3 -B check.py` for both example seeds. It checks fresh scoring,
whole-portion arithmetic, full sorting, exact types and retained replies.
Hand examples include duplicate cards, tied scores, zero stock and winners
at the two final positions of a 2048-card list.
