# Reconciling terminal fees by vessel call

The terminal charges each lot for loaded containers, empty containers and refrigeration. A refrigerated container also pays the loaded rate. Every posting for a call applies to every lot on that call, including repeated lots and signed rebates.

The ledger numbers calls consecutively. The manifest begins with one lot per call in that order. The specialist copies references to these rows into a private list and adds later quantities by call offset. Charge postings arrive grouped in the same order, so one pass sums their three rates. A final call can have just one posting.

For each container class, multiplying the total quantity by the total rate distributes over every matching pair. Three products per call therefore give the exact bill in cents. Work and temporary storage are linear in ledger size. Missing call numbers or reordered leading lots would require a different index.
