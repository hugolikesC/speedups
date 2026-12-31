# Summing short runs of changing rates

For up to sixteen positions, the solver totals additions and constant multiples separately. When a comparison selects two fixed rates over the full range, its match count determines the answer. Strict inequalities shift by one before completing the square. Integer square roots give inclusive bounds, clipped to the requested positions. Equality uses a short list count so a repeated root contributes once.

Nested decisions split the remaining positions between branches. A singleton goes straight to point evaluation. Products of varying terms need aligned values, so the solver combines their sequences position by position. Mixed branches inside these products can evaluate both alternatives. Temporary lists and iterator setup can outweigh the work saved on simple trees. Inputs must already be valid.
