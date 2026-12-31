# Squared timing error across camera cuts

Each choice of three boundaries gives shot lengths a and b. Reversing
the timeline exchanges them. Marking one frame in the first shot gives
C(n+1,4) choices. Marking two distinct frames there in order gives
C(n+1,5). One mark in each shot gives C(n+2,5). Adding one position
after each allowed equality turns these into strictly ordered choices.

Since a² equals a plus twice the number of pairs in that shot, the
means of a, a² and ab are respectively (n+1)/4, (n+1)(2n−1)/20 and
(n+1)(n+2)/20. Expanding the squared error and multiplying by C(n,3)
gives an integer total.

The calculation uses a fixed number of operations. Stretch factors
from one to three and targets from −12 to 24 bound the linear factor
by 14n+502 in magnitude. The solver switches to arbitrary precision
before intermediate products can overflow.
