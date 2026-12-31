# Scalar polynomial sums across related tables

This adaptation of the AS grouped engine removes root labels, sorting and separate group counts. A singleton selection needs only predicate checks and arithmetic. Once expansion leaves one product, each remaining edge can deliver its answer as a single stream.

For a larger polynomial, split each term into a subtree product and an outside product. Group proportional coefficient rows or columns on the smaller side. Include the constant product in this step. For example, a parent factor times a child value minus that same parent factor requires only the conditional sum of child value minus one. An omitted subtree still contributes its multiplicity wherever needed.

Each product uses fields from the same physical row. Sibling selections are independent given that row. Equality buckets and ordered prefix or suffix sums therefore supply exact conditional contributions. Uniform contributions become coefficients, so a zero removes only its own terms.

Distinct products can still require many columns. Sorting, large integer powers and symbolic setup can dominate short jobs.
