# Count inspection bundles by conveyor shift

This solver uses the six fixed parcel tables. It counts sensors by station and sums their weights. Each stop contributes that station count and the station sum multiplied by its own weight. The same operation combines stops by belt and tests by run. A separate index summarizes tote scans.

Adjacent parcels share a scan lookup only when shift, run and tote all agree. The solver combines these contributions until the run or shift changes, then applies the run totals. A dictionary reunites separated portions of each shift before audits contribute to the output.

Independent choices multiply counts and weighted sums. Alternative rows add them. A matching bundle still counts when its weight is zero. Shuffling can remove all savings from adjacent matches. Storage grows with distinct keys, and the final shift labels require sorting.
