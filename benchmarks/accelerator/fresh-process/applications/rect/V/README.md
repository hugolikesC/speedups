# Reviewing warehouse stock movements

Eight aisles are paired into four bays. Each scan records an aisle and a signed stock change. With probability one fifth, a receipt adds 6, 12 or 24 units. Otherwise a pick removes one to six units. Uploads contain 8 to 24 scans, possibly fewer at the end, mostly from one bay.

A review selects an upload uniformly for three to six requests, subject to the remaining quota. It starts with the main aisle and may revisit it, widen the filter, poll for new rows or edit bounds independently. Each view asks for movement count and net units. The model omits long overlapping windows and stock balance constraints.
