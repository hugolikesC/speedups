# Advancing a three-leg art trolley

The first three fields describe tray loads and the next three describe travel times in seconds. Each tick charges the current leg before rotating both triples. After three ticks every schedule field is back in place. A complete circuit therefore adds the sum of the three loads to the transfer count and the sum of the travel times to the driving time.

Divide the tick count by three. Multiply each circuit total by the quotient, include the first one or two legs for the remainder, then rotate the schedules by that remainder. Parking adds ten seconds per tick. Handling adds eight seconds per tray moved during this call. The opening transfer count has already been charged.

The shortcut assumes a fixed route and tariff. It also preserves signed inputs and arbitrary opening totals. It uses a constant number of arithmetic operations and temporary integers. Under the specified input bounds, even the elapsed total has magnitude below 2⁷³. The checks independently compose a matrix recovered from single-step observations.
