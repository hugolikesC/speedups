# Garden guide exhibit signs

A public garden publishes several self-guided walks together. Each stop
names an exhibit by its permanent code. The displays mentioned most often
get a sign review. The review reserves space on each display's own rail
and tells the print room how many cards and sheets it would need. Drafts
are previews and do not consume stock.

## From a guide to print requests

The setup is `(k, catalogue)`. A catalogue row gives a distinct exhibit
code, number of language editions, available rail length in centimetres,
and counts of current wide and small cards already printed. Each edition
requires one card. Stock counts cover distinct editions and lie between
zero and the edition count.

A frame supplies the entire guide as bytes and a tuple of absolute field
replacements. For exhibit `Fern_Court`, the fields are `Fern_Court_cm`,
`Fern_Court_wide` and `Fern_Court_small`. Updates apply at that frame
and remain effective even while the exhibit is off the shortlist.

1. `words(vocabulary, k)` uses the catalogue codes in their original order.
   Codes are case-sensitive ASCII words made of letters, digits and
   underscores, starting with a letter or underscore. Only complete words
   count. The top k distinct codes are ordered by decreasing frequency,
   breaking ties by catalogue order, including ties at zero. Unknown words
   never enter the catalogue.
2. Each selected code and its edition count become a request to `watch`.
   Choose 28 cm cards if every edition fits, otherwise try 14 cm cards.
   Read only the stock for the chosen size. If neither fits, use the guide
   alone and read no stock.
3. `then` calculates the print plan from the chosen width, edition count
   and ready stock. A 56 cm sheet yields two wide or four small cards.
   Round up separately for each exhibit. The result pairs each code with
   `(format, reserved_cm, new_cards, sheets)` in shortlist order. Guide-only
   entries have format `guide` and three zeros.

For example, three editions on a 42 cm rail take three small cards.
With one already printed, the plan reserves 42 cm and requests two new
cards on one sheet. Widening that rail to 84 cm switches the request to
wide stock.

## Revisions and costs

The local session changes one stop at a time or revises rail and stock
records. Unchanged parts of the guide can keep their word counts. The
same exhibit may move up or down the shortlist while its plan remains
valid. Different exhibits can also share the same print calculation.

The turnover session replaces all walks and refreshes every booking and
stock record. Discovering unchanged text and maintaining subscriptions
can cost more than fresh counting and a few arithmetic operations. The
direct path counts words with a byte expression, stably sorts catalogue
positions and computes the same plans from current fields.
