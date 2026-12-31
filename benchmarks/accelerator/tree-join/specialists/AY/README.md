# Reconciling payment and packing histories by basket

This solver assumes BT’s four tables, fixed join columns and store grouping. It indexes payment counts and signed totals by basket, reserving two more slots per basket for packing statistics. A second index summarizes label counts and signed totals by parcel.

Each line adds its parcel’s label count and its quantity times the label total. Both lookups must succeed before either update. The first missing key consumes only the unmatched line. Subsequent lines use explicit membership checks.

For each basket row, payments and packing choices combine independently. Multiply their counts and multiply their totals by the basket weight. Add both results by store, retaining duplicate rows and groups with cancelling weights.

Storage scales with distinct payment keys, parcels and stores. The solver indexes even events that no basket needs. Sorting depends on the number of matching stores.
