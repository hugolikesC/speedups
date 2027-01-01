# Keeping similar loop names distinct

Four examples test how a reader identifies names. The first binds
`a1`, `a`, `a10`, `a_1` and `A1` in that order. Substituting short
prefixes first would corrupt several references. Another embeds the
words used by the comprehension inside longer identifiers. An
800-character line uses two indices and a parameter distinguished only
by their final letter. The fourth mixes visually similar letters with
adjacent minus signs.

The other examples collect repeated terms at the coefficient and offset
limits, retain operations even for an empty range, distinguish grouped
products from left-associated products and reach 63 expression nodes at
depth 24.

The checker walks Python syntax trees, builds each bound from earlier
names and compares every tuple, leaf and type. It never computes the
range totals.
