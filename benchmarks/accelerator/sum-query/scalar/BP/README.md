# Choosing a root for a scalar sum

The grouped solver G fixes the first table as the root. A scalar answer needs neither labels nor separate match counts. This version moves the root toward the fields whose exponents vary between terms. If all variation lies beyond one edge, reversing that comparison makes the old root side contribute the same factor to every term. For a single product, the same rule moves toward its referenced fields.

Six bits per exponent hold up to 48 factors. Equal products combine before planning. Independent components fold into coefficients, preserving multiplicity even for unused rows. Each row multiplies its own fields and the sums from its children. Fixing that row makes sibling choices independent.

A single requested product streams through each branch. Equality uses buckets. Ordered comparisons select prefixes or suffixes. Multiple products share lookup positions and common row factors. Signed buckets can cancel globally while a selected subset still contributes. Only proven zero contributions are skipped.

Planning can dominate tiny inputs. Many distinct products increase storage, and reversing an edge can move sorting to a larger table.
