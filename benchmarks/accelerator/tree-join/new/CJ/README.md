# Boat tour capacity by service week

A coastal operator records departures and occasional cancellations. Each boat usually sails its regular route. A cancellation adds a matching ledger entry with weight minus one. The root groups entries by service week.

A route joins to its stages. Each stage ends at a port offering basic passage and up to two optional shore visits. The basic choice keeps stages without excursions in the join. Separately, the assigned boat joins to its decks and their benches. A bench holds one or two passengers.

A complete choice pairs one stage and visit option with one bench for one ledger entry. The count includes cancellations. The weighted sum counts available seats across stage options after reversals. A seat can appear several times. This model ignores bookings and shore capacity.

Five stages, three choices, two decks and twelve benches per deck bound each entry at 360 combinations. Small inputs truncate catalogs.
