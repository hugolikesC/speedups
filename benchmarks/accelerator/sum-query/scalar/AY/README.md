# Computing a single sum across related tables

This evaluator adapts CI’s grouped algorithm. It keeps packed field exponents and combines like terms, but the root sums contributions directly. It builds no group labels and requests counts only when a term needs row multiplicity. Fields from a single-row table become constants.

An unconditional edge separates two independent components. Replacing one component by its scalar sums lets remaining terms combine or cancel before the next component runs. Inside a component, each child supplies the sum of qualifying choices for each parent row. Multiplying these sums with that row’s own fields preserves correlations and counts duplicate rows separately.

A single projection uses a key dictionary and, for ordered comparisons, cumulative sums. Multiple projections can share comparison boundaries. Each edge retains up to four repeated results during the call. Signed contributions can cancel across different keys, so a zero grand total alone cannot rule out matches.

Planning can dominate tiny queries. Many distinct projections can require repeated scans, and wide integer products increase arithmetic costs.
