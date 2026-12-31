# Concert ticket promotions by sales outlet

Each ticket order names a show, sales outlet and admission tier. A show identifies one venue and one tour. The tour supplies a merchandise catalogue, and each item lists its variants. Several shows share a catalogue. Web orders use outlet zero. Each table is shuffled separately.

Count one offer per order and matching variant, grouped by outlet. Repeated orders count separately. For promotional points multiply signed ticket quantity, show multiplier, venue participation, item points and variant availability. Refunds subtract points. An unavailable variant or inactive venue contributes zero points but still counts.

Each tour has at most ten items with up to five variants each. The generator caps both allocations for small samples. Unique show and venue keys therefore limit the join to 50 times the order count. The checks count offers by tour and independently count orders per variant. This synthetic model ignores stock depletion, tour dates and links between refunds and specific sales.
