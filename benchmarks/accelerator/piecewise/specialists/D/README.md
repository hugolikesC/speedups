# Pricing label shipments at cumulative discounts

For a starting load s, write d = 2s − 1. The first k shipments contain V(k) = k(k+d)/2 cartons. Each discount guard stores the constant 2(s−T), which gives its target T directly.

A shipment reaching T receives the discount on its entire load. The last undiscounted prefix therefore satisfies V(k) ≤ T−1. Completing the square gives (2k+d)² ≤ d²+8(T−1). One integer square root and floor division recover the largest k exactly. Unreached targets need no square root.

Charge the full volume at the lowest rate reached, then add each price difference on its earlier prefix. The strict handling cutoff adds a separate fee for each qualifying shipment.

This calculation assumes consecutive loads increasing by one and the supplied ordered discounts. Checks include exact threshold hits, empty plans and large invoices verified by binary search and averaging the endpoint charges within each rate interval.
