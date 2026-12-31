# Total waiting time for postcard batches

Batch i contains A + Bi cards and occupies the press for C + Di seconds. Before its setup starts, it waits for i earlier batches. Their durations sum to Ci + D times the number of pairs among i items. Multiplying by the card count gives waiting postcard-seconds for batch i.

In the binomial basis, this cubic has coefficients C(A + B), 2BC + D(A + 2B) and 3BD for orders one through three. Summing over n batches raises each binomial order by one. Factoring out n(n − 1)/24 leaves a short expression using the extrapolated card counts at positions −1 and n.

The specialist reads the four coefficients from the supplied expression and assumes exactly the strict earlier-batch range. The final division is exact because the formula sums integer contributions. Arithmetic takes a fixed number of operations, with integer widths growing with the schedule. Different queue rules require a new derivation.
