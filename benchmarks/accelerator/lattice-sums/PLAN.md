# A charge that can switch on every step

For each integer x from zero through n−1, compute two floors

```text
y = (a*x+b)//d
z = (p*x+q)//r
```

Choose the yes or no polynomial by comparing y with z. Both charges are cubics in x and y, so a rate can depend on either the position or the first rounded count. The second line is used only in the comparison. All arithmetic is integral. This includes rules that depend on a remainder. For example, with y = x//2 and z = (x−1)//2 the condition y > z is true on even positions only. A trillion positions can have a trillion changes of rule.

## How one comparison becomes a few sums

It suffices to handle y ≤ z. Use z−1 for strict inequality, swap the two outcomes for complements, and subtract the two cumulative conditions for equality. Charge the default polynomial everywhere and add the difference P between the two charges only where the comparison holds.

Let U and V be the fractions before rounding. The difference V−U is affine. Where V ≥ U the condition always holds. Where V ≤ U−1 it never holds. In the remaining strip U−1 < V < U, z can only be y−1 or y. There may be arbitrarily many switches between them.

Choose a polynomial F satisfying F(x,t)−F(x,t−1) = 12·P(x,t). Its coefficients are integers because the sums of powers up to three have denominators dividing 12. The identity is polynomial and holds at negative t too. In the strip, F(x,z)−F(x,y−1) is either zero or the required charge difference times 12. Both terms are degree-four polynomials evaluated on one rounded line. The second uses the original intercept minus its divisor.

The [implementation](geometry.py) computes strip boundaries by integer division. Each strip is contiguous in x, so a difference of two prefixes gives the exact sum. This replaces many switches with a bounded number of [fourth-degree calculations](quartic/PLAN.md). The cost still depends on arithmetic precision and the line denominators.

## Checks before timing

The [independent checks](control.py) cover 2,000 primitive identities, 3,600 direct schedules, 252 large jobs using residue classes, 120 alternating schedules with closed-form answers and 48 separated schedules. The examples include signs, ties and zero lengths. These checks cover the construction. Direct comparisons with application code and specialist formulas will determine where it helps.
