# Sharing regular maintenance circuits

A catch-up list contains at most seven visits and ends at a regular appointment. After seven steps every crew is on its repeating circuit. Longer lists would invalidate this shortcut. Work order numbers need no particular ordering.

The specialist walks short requests directly. For sparse batches it groups longer requests by their seventh-step destinations. One circuit traversal collects every requested entry on that circuit, recording positions and cumulative minute balances. Denser batches index regular appointments on demand and store adjusted positions and balances for repeated catch-up starts.

If the entry has rank r and k steps remain, dividing r + k by the period gives the complete turns and final rank. Charge those turns, add the final prefix, subtract the entry prefix and include the first seven visits.

The density cutoff is heuristic. Expected work is linear in states plus requests. Sparse batches retain one circuit at a time, while dense batches may allocate a slot per state.
