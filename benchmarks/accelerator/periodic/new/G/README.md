# Posting orders from a pallet line

A distributor repeats a manifest for two or three stores. Each store receives two or three pallets of cases. A tick feeds a pallet to wrapping, moves the wrapped pallet to labelling and stages the previously labelled pallet.

The first two state fields count cases at wrapping and labelling. The next two hold staged cases and their subtotal in cents. The last two track cases shipped and cents invoiced. Each departing pallet adds its case count and value to staging. On the final pallet the line posts the staged count, bills the subtotal plus a dispatch fee and clears staging.

The line can start partway through an order. Both stations refresh within two ticks and staging resets at every dispatch. Only the ledger grows, at most linearly. The model assumes uninterrupted feeding and fixed prices, with no shortages or returns.
