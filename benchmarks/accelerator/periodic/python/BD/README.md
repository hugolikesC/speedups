# Sharing repeated pieces of an affine schedule

Short runs apply each simultaneous update directly. For longer runs, equal steps share a symbol. The shortest rotation preserving the symbol sequence identifies an exact repeating block. Within that block, each disjoint occurrence of a frequent adjacent pair can use the same composed map. The second step acts after the first. Eight copies of A followed by B need four compositions instead of eight. A partial block always uses the original steps.

A complete reset discards preceding work. Otherwise the solver probes at most d + 1 block updates in dimension d. Positive-order differences evolve under the linear part alone. Repeated first differences therefore certify repeating increments. A vanishing higher difference stays zero, allowing exact binomial extrapolation. Remaining cases use binary squaring. One field admits a geometric sum.

For period p and horizon t, dense arithmetic costs O((p + log(t + 1)) d³) operations. Sparse updates can become dense. Large integers increase costs, and searching for repeated pairs may add overhead when there are none.
