# Target bytes for a shared link panel

Each document checks every link in the panel. The left table supplies the document count in field 1 of each folder. The right table supplies target bytes in field 3 of each link. Indices start at zero.

Distributivity turns the sum over all pairs into the product of the two column sums. Every occurrence contributes independently, including repeated targets and identical rows. No matching or sorting by identifier is needed. Empty inputs and cancellation yield fresh zero integers.

Each partial sum has magnitude at most 16,384 × 1,000,000, strictly below 2³⁴. Signed 64-bit addition therefore suffices. When either sum has magnitude at most 2²⁹, the product has magnitude below 2⁶³ and also fits. Otherwise the solver multiplies with `math/big` from the outset.

The two scans take O(L + R) time for L and R rows, with constant auxiliary space.
