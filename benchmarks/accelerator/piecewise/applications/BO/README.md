# Usage credits for a document preview subscription

A workspace receives a fixed number of included previews for one subscription term of n days. Extra previews consume wallet credits. The introductory rate applies to the first half of the term, including the middle day for odd lengths. A one-time credit posts on the first regular-rate day if that day exists. The report gives net credits spent. A negative total means the wallet gained credits.

The forecast starts with b previews and increases by 2h each day. Before day x the workspace has requested x times (b + h times (x − 1)) previews. Two quadratic tests locate the allowance boundary. A fully covered day costs nothing. On the crossing day only the excess incurs charges. Later days incur the full daily charge.

The model assumes uninterrupted growth and a single allowance with no resets. Large horizons exercise integer arithmetic beyond realistic subscription lengths.
