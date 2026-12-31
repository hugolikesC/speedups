# Distinct roots less than one index apart

Expanding each quadratic around a chosen index forces large terms to cancel. Root separations range from 10⁻³⁰ to 1 − 10⁻¹⁸. Rounding can merge the roots or invent an integer match.

The first cases test equality at zero, a surcharge of 20 at index one and a positive interval containing no integer. Two more place an integer at the upper or lower root. The boundary case excludes the match at the stopping index. The product has overlapping real intervals that select different integers. The final case negates one term of a telescoping falling factorial sum.

The checker verifies each separation from the discriminant. Only integers bracketing a vertex can differ from the outside branch. It sums that background polynomial by forward differences, corrects those positions once each and checks short windows directly.
