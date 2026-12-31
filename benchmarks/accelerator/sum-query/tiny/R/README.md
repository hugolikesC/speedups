# Exact sums over tiny tables

Use `solve(tables, edges, expr)` for at most 4,096 candidate combinations and 128 rows per table. The result is one integer. Duplicate rows contribute separately.

When each factor uses only one table, evaluate those factors per row and multiply their values. Fixing a parent row makes its child branches independent. Sum matching weights within each branch and multiply those sums into the parent weight, working from leaves to root. Two or three child rows need no index. Rows sharing a comparison key always qualify together, so their signed weights can be added first.

More complex sums can require aligned row references for every match. Dense matches and cheap arithmetic may favor direct loops. Setup counts even on tiny inputs.

Run `python3 -IBS -bb check.py` for independent enumeration checks.
