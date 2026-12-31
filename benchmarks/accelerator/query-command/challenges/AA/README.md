# Reversals in a synthetic billing ledger

A dispatch adds a charge and its reversal carries the same quantities with the opposite sign on one factor. Quantities multiply across packaging levels and tariff components. The data deliberately push those factors to the input limits.

With no tariff, a dispatch contributes nothing. With four identical tariffs, 128 dispatches followed by their reversals reach a running total above 2^128 before returning to zero. Cancelling quantities can still leave handling fees. Repeated component lines must each contribute.

Three cases land on the largest signed 64-bit integer, the smallest one and the first integer above that range. They test a one-cent adjustment, mirrored books and a strict tariff cutoff. Two more totals exceed the range in opposite directions. One formula expands to 64 products.

The checker inspects the syntax and visits every combination using exact Python integers.
