# Cut liners for retail display counters

A shop fitter needs the total area of removable liners for a batch of
display counters. Each order records a layout code, number of identical
counters, surface depth and rear cable channel depth. Each display zone
records its layout code, left and right edges and the clearance for a front
price strip. All distances are in millimetres.

Every counter needs one liner per matching zone. The order quantity scales
each piece's area. Six-millimetre divider gaps separate adjacent pieces.
The result is net material area in square millimetres, excluding cutting
waste and spare stock.

Each layout has an initial order. Some standard layouts attract many
repeat orders, and layouts vary in zone count. Both tables contain exactly
the requested number of rows.

Run `python3 -IBS -bb check.py` to compare small orders with a calculation
that subtracts uncovered areas from whole surfaces.
