# Exact energy for four lighting banks

The caller must supply BU’s fixed expression. The specialist uses its coefficients directly. Tables 0 and 1 contain opening and closing presets. Their column k gives levels a and b for bank k, from zero through three. Table k + 2 supplies fixture count c, idle power i, linear coefficient l and quadratic coefficient q. A combination contributes 100 times the sum of these bank values.

`c × (30000i + 150l(a + b) + q(a² + ab + b²))`

For N openings and M closings, the endpoint sums become `MΣa + NΣb` and `MΣa² + Σa × Σb + NΣb²`. The constant term repeats NM times. Each package contributes its own products ci, cl and cq, preserving correlations.

When adding a bank, multiply the accumulated total by its package count and its subtotal by the number of earlier package choices. Adding these quantities counts every combination. Extra unused tables contribute only their lengths. Any empty table forces zero.
