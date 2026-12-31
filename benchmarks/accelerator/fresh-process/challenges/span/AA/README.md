# Equal sums hide changes in extrema

Each batch opens with two equally long ranges whose sums agree and whose minima or maxima differ. The first example compares the pair −1 and 1 with two zeros. Reusing the entire answer by length and sum would return the wrong extrema.

The six small cases include every half-open interval. Moving a boundary past one copy of a tied minimum preserves it until the last copy leaves. In another case two eight-element blocks share all three answers, yet their middle four values give different minima and maxima.

The six larger cases balance pairs around a common center. Queries cover whole pairs, cut them apart and cross between bands. The final two batches exercise totals beyond signed 32-bit limits in opposite directions.
