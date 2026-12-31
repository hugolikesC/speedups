# Ticket desk transaction reports

A ticket desk posts a morning file and an evening file each day. A tick posts one file. The first four fields hold sale and refund counts for the next two files. The report tracks cumulative transaction rows, signed ticket value, processing fees and payout. Each ticket costs 1,750 cents. Both sales and refunds incur nine cents per row, plus a single 40-cent charge per file.

The payout uses the newly posted totals. The pending files then rotate together. Each shift sells three more tickets on its next day and repeats its refund count. Refunds may cover earlier purchases.

This synthetic projection assumes fixed prices and fees. Opening report totals are zero. Shift counts grow linearly and report totals grow quadratically. With at most 100 initial sales per shift, even a quadrillion files keep all results and affine entries below 2 to the power 113 in magnitude.
