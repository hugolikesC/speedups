# Short production lots

The packing calculation counts occurrences of each of at most four shifts directly from the schedule. The final three intakes or surviving initial batches determine station contents. Conservation gives the finished count without building rate or station lists.

The label calculation needs no imports or prefix table. It sums one circuit only on the first wrap and uses a signed slice for the remaining displacement. Repeated slices can cost more than a prefix table for many queries. The tray accumulator assumes six editions at most.
