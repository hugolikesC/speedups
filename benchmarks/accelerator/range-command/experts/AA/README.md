# Squared gap differences on a ticket roll

Fix the distance h between the outside tickets. Placing the middle ticket j positions from the first gives a gap difference of h minus twice j, measured in strides. Summing its square for j from one through h minus one gives twice C(h,3). There are n minus h possible starting positions. Summing C(h,3) over successive prefixes gives C(h+1,4), and summing those prefixes gives C(n+1,5).

The result is the product of five consecutive integers centered at n minus one, multiplied by stride squared and divided by 60. Rolls shorter than four contribute zero. With stride from 1 through 12, the numerator fits signed 64 bits through 2,049 tickets. Larger rolls use arbitrary precision for every large product.

Tests enumerate short rolls and use four power sums for lengths up to a trillion tickets.
