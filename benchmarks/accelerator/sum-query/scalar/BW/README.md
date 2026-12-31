# Scalar sums over related tables

AE tracks output groups and counts. Here the root sums directly. A subtree supplies a count only when a term uses none of its fields. Independent components fold into coefficients, with a common factor applied once.

On every valid selection the two fields of an equality agree. Replacing the child key by its parent field before expansion can cancel whole terms. Six bits per column hold all exponents. Factors from one row stay together. Given that row, the child selections are independent, so their matching sums multiply.

Equality uses key totals. A not-equal comparison subtracts those totals from the full sum. Ordered predicates use sorted prefixes with precise tie boundaries. One power pattern skips the lookup plan. Multiple patterns share boundaries. If every parent selects the same prefix, one sum per pattern suffices. Repeated results stay available until their last use.

Planning can dominate tiny inputs. Many distinct powers require extra scans, and overlapping reuse can retain several columns at once. A zero total across different keys cannot establish that every key contributes zero.
