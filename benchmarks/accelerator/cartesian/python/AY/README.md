# Sum products using moments of individual tables

Expand the formula into monomials and combine coefficients of like terms. One byte per field in an integer records how often the field occurs. Adding two such integers combines the exponents for a product. A tree with at most 127 nodes has at most 64 leaves, so no exponent can carry into the next byte.

For each table, a moment sums the specified product of fields over physical rows. Repeated fields stay together on the same row, preserving correlations. An unused table contributes its row count. Independent choices across tables let us multiply these sums, then multiply by the coefficient and add across terms.

Each call caches moments by table and exponent pattern. Degrees one through four have dedicated loops. A zero moment ends the current term. Many distinct moments on one large table still require many scans. For a single table, evaluating the original expression once per row may require less work.
