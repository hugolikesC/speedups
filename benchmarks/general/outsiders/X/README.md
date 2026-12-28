# Loading ordered cartons onto roll carts

This application uses the `pages` operation from target X. A warehouse picks
cartons in delivery order. Each tray is one carton deep. The loader fills
it from left to right, then starts the next tray when the next carton will
not fit. A full stack starts a new cart. Every cart in a proposed layout
has the same dimensions.

## Inputs and answers

The data pair contains the vertical pitch of a loaded tray and a tuple of
carton widths. Each request gives the usable tray span and the height
available for stacked trays after deducting the cart base. All dimensions
are integer millimetres. Widths include handling clearance. Cartons stay
upright in their original order. Depth and weight are outside this model.

The reply to one request is a tuple of carts. Each cart lists the exclusive
end indices of its trays in a tuple. Indices continue across carts. For
widths 330, 260, 430, 140, 400 and 250, a span of 650 fits three pairs.
A pitch of 210 and height of 420 put two trays on the first cart. The
result is `((2, 4), (6,))`.

Generated layouts always accommodate each carton and at least one tray.
For the full operation contract, pitch must be positive and other dimensions
nonnegative. The specialist also follows the forced placement rule for
undersized requests, taking one carton or tray to make progress. Such
answers do not establish physical feasibility.

## Traffic and specialist

The ordinary case evaluates six standard cart models for each of six routes
with different overhead clearances. A pick list contains 48 groups of one
to three cartons from a small catalogue. This gives discrete equipment
choices and repeated carton sizes in place of fine adjustments to a text
frame. The adverse case compares 32 individually measured frames with a
manifest of assorted cartons. Exact spans may rarely recur.

The specialist packs trays once per distinct span encountered. It groups
those ends into carts on demand, caching each grouping by the number of
trays that fit. A new span needs a linear pass over the cartons. A new
grouping copies each tray end once. Both tables are local to the call.
With many distinct spans the table can retain one set of tray ends per
request while avoiding little work. All plans retain input request order.

Run `python3 -B check.py /path/to/trial.py` using Python 3.10 or later.
The checks compare complete nested tuples and their types with an independent
loader, including empty lists, exact fits and oversized items.
