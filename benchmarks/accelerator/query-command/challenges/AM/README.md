# Signed movements through nested packaging

A warehouse tracks a signed order movement through pallets, crates, cartons, kits, bags and parts. Each packaging row maps an incoming code to the next code and gives quantities issued and reversed per incoming unit. The final part row supplies a cutoff day. Only earlier postings contribute signed grams per part. Each complete path contributes its signed mass adjustment.

Six differences produce 64 products when expanded. Nearly equal counts can hide a unit difference behind very large products. Opposite movements can cancel after traversing a shared chain. Rows reaching different cutoffs must keep their separate posting totals. Identical rows count with full multiplicity.

The cases include both signed 64-bit endpoints, the next positive integer, a wide negative total and an empty tier. The checker walks physical rows and evaluates the original arithmetic tree with exact integers.
