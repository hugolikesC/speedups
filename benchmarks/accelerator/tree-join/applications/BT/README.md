# Reconciling store baskets and parcel labels

A store reviews payment and shipping histories together. Baskets have roughly four packed lines on average. Every basket starts with one payment and may have a split tender, failed attempt or reversal and replacement. Some baskets ship in two parcels. Each parcel receives an initial label and may have a status update or cancellation.

Payment events and packed lines join independently to the basket ID. Each line also joins to its parcel’s label history. Grouping by store counts all combinations, including duplicate entries. Sales and returns carry opposite signs. Each contribution multiplies that sign by the line quantity and both event signs. Reversals and cancelled labels offset earlier contributions. Informational events contribute zero weight.

Each of the n lines matches one basket, one to three payments and one or two label records. The result covers n to 6n combinations. The model omits partial shipments awaiting labels and does not track monetary amounts.
