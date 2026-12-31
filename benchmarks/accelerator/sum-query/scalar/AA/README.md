# Scalar sums across comparison trees

BQ builds counts and totals by root label. This version sums directly at each independent root. A branch needs a count only when a term omits its fields. Isolated tables contribute first, so terms can merge or cancel before the solver builds comparison indexes.

Each product records six bits per column exponent. At most 48 factors fit in the expression, so multiplying products by adding these codes preserves every exponent. Fields from one row stay together. Given a parent row, the choices in separate child branches are independent, so their weighted sums multiply.

When all terms use the same child product, the solver combines its weights once. A zero then removes the parent row from every term. Other branches share equality buckets or ordered prefix sums and retain repeated results until their last use.

Tiny inputs still pay for expansion. Distinct products can require repeated scans, and several reusable vectors may occupy memory simultaneously. Large powers also increase integer costs.
