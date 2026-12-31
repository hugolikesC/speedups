# Rolling differences over stable intervals

At index x, shift each active comparison to offsets t starting at zero. For inequalities, choose the sign and integer constant so the first change occurs when a positive value becomes nonpositive. Integer square roots locate that crossing. For an upward parabola, the interval between roots might contain no integer. Equality tests check exact divisibility and keep adjacent roots together.

Each active branch supplies forward differences at x. To multiply f and g, the product rule pairs difference i of f at x with difference j of g at x+i, weighted by the binomial coefficient C(i+j,i). Adding each next difference advances g by one position.

Over w positions, Newton’s formula gives difference j the total weight C(w,j+1). Orders at least w contribute nothing. Vectors hold at most nine integers.

With N nodes and R intervals, arithmetic work is O(NR) under the degree limit. Frequent switches can force repeated visits to unchanged subtrees.
