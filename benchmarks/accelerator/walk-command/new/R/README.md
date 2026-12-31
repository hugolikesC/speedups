# Municipal bin collection time against budget

A dispatcher compares projected collection time with a two-minute allowance per stop. Each state identifies a group of bins. A departure charges setup, lifting, access delays and travel to the next group, less 120 seconds. Positive totals indicate overtime against the allowance. A query returns the next stop and the accumulated difference in seconds.

Each district has a recurring round. Trucks alternate direction on adjacent streets and unload before repeating the round. Compact streets have more bins per stop and shorter drives. Missed lanes can feed directly into a regular street or merge with another recovery run. Requests mix morning dispatches, recovery starts and handovers at individual stops.

Every route and delay stays fixed during a projection. The model excludes live traffic, changing fill levels and driver breaks. Very long horizons exercise exact accounting beyond a practical shift.
