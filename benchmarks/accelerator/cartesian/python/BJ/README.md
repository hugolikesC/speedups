# Summing out a table at its last use

A source mask records which tables each subtree uses. The evaluator sums over tables confined to that subtree. It keeps a sparse polynomial for fields needed elsewhere. Independent factors can therefore multiply their totals directly. Eight independent differences in the checks combine as eight numbers, avoiding a global expansion into 256 terms.

At addition or subtraction, each side repeats once per combination of rows already summed out of the other side. Unused tables supply their row counts at the end. A shared table stays symbolic until all its occurrences meet. Its column powers multiply within each physical row before summation, preserving correlations and duplicates.

Each exponent occupies seven bits because the formula has at most 64 leaves. Equal terms merge and zero coefficients disappear. Shorter tables are eliminated first when several become available together. A heavily shared formula can still expand to 256 terms, and each distinct local product can require a separate scan.
