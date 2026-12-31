# Narrow key clusters with distant outliers

A few exceptional keys can stretch a narrow cluster across the entire signed 32-bit range. A table with one slot per possible key could then need billions of slots. Only eleven distinct keys occur in the largest paired cases.

The compact control and its stretched copy have identical positions and weights. Moving four outer keys and their matching filter bounds preserves every comparison, so every count and sum must agree.

Other cases separate an empty selection from a nonempty group whose weights cancel. For example, five rows with key zero sum to zero, while their first two weights already exceed a signed 32-bit total. Equal or reversed bounds select nothing. Even the widest legal filter excludes the maximum key.
