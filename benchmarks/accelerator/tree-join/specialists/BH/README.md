# Freight audits by destination zone

The solver specializes the six BW tables and their fixed join columns. Desk counts and weight sums accumulate by pool, then by warehouse number after multiplying each sum by its warehouse exposure.

Status records accumulate by package number. Each physical package row combines its status totals with the checklist for its handling class. Independent choices multiply counts. Their weighted sums multiply by distributivity, including the package value. Add those contributions by manifest number. Finally, each manifest combines its package and warehouse results with its priority and contributes to its destination zone.

Package and manifest lookups use arrays bounded by the respective table lengths. Explicit range checks route negative and oversized keys to dictionaries. Sparse inputs still pay for those arrays. Duplicate identifiers contribute separately. Only missing matches discard a group, so zero credit and cancellation retain their counts.
