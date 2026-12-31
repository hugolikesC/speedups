# Four comparisons in one tree

Every example uses both strict and inclusive bounds in both directions. In the hinge case, two copies of zero face four branches with identical keys. The strict branches each allow one choice. The inclusive branches each allow three. Each root copy therefore contributes nine matches. Changing any one boundary changes the answer.

A chain can have matches on every individual edge yet admit no complete choice. Moving its last cutoff by one releases two choices with opposite scores. Dropping a zero total would hide that group.

Other cases test mismatched column positions, descendants that eliminate apparent matches, exact products beyond 64 bits and repeated powers of differences across branches. Reversing rows preserves every result.
