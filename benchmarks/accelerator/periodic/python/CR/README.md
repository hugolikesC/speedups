# Changing the matrix product as a schedule advances

Short runs apply simultaneous updates directly. Longer runs check up to four periods for a repeated state, repeating increments or constant second differences. Every positive-order difference advances by the same linear map. A repeated increment therefore proves a cycle of increments, even when totals keep increasing.

Otherwise the solver composes a period in execution order. Binary powering applies selected powers to the state and squares the operator. Each product rechecks the rows. Constants and copies need little work. Rows with at most half their input coefficients active use indexed additions. Denser rows share transposed columns for integer dot products.

If every row reads at most one field, doubling can follow weighted references. A trace equal to the dimension prompts a finite difference test. Only a vanishing difference licenses binomial extrapolation. Any incomplete period runs last.

For dimension d, period p and q full periods, worst-case arithmetic costs O((p + log(q + 1)) d³) with O(d²) extra space. Dense transitions and large integers can dominate. Probing adds work when shortcuts fail.
