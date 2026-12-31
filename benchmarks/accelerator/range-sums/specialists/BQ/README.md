# Counting chapter comparisons by marking positions

For a book with n chapters, let u and v be the lengths of the earlier and later units. A grid has a + qu questions and b + gv goals. The specialist reads all four coefficients from the supplied expression. Expanding the grid area requires the sums of 1, u, v and uv.

Reserve one chapter per unit. Distribute the other n minus two chapters among the unused prefix, the two units and the unused suffix. These four nonnegative counts give C(n+1,3) grids.

Marking one chapter in the earlier unit counts each grid u times. Its remaining chapters split into two groups around the mark, giving C(n+2,4) choices. Marking the later unit gives the same count. Marking both gives C(n+3,5) choices.

The formula shares factors and uses one exact division. It takes a fixed number of integer operations and assumes adjacent nonempty units with uniform chapter rates. Shorter books yield zero.
