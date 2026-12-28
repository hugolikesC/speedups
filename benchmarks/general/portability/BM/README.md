# Pricing one store item across two sellers

Each request asks for one seller to supply the entire quantity. A shopper
can switch between the lowest delivered price and the earliest availability.
The two offers describe a snapshot. A quote does not reserve stock.

## Record and answer

Each row has 19 plain integer fields. The first three are quantity, service
and priority. Two groups of eight fields follow, one per seller in display
order. Each group contains available stock, regular unit price, bulk minimum
quantity, bulk unit price, pickup days, dispatch days, standard shipping fee
and express shipping fee.

Quantities and bulk minimums are positive. Stock, prices, fees and days are
nonnegative, except that pickup days or the express fee can be −1 to disable
that service. Amounts are in cents. At or above the bulk minimum, the bulk
price applies to every unit. The service codes determine the fee and wait.

| Code | Service | Fee | Days |
|---|---|---|---|
| 0 | Pickup | Zero | Pickup days |
| 1 | Standard | Standard fee, waived on a merchandise subtotal of at least 7,500 cents | Dispatch days plus three |
| 2 | Express | Express fee | Dispatch days plus one |

Exclude sellers without enough stock or the requested service. Priority 0
minimizes the total including fees and breaks ties by days. Priority 1
minimizes days and breaks ties by total. An exact tie goes to the first seller.

Each answer contains the seller number (1 or 2), merchandise subtotal, fee,
total and days. With no eligible seller it is `(0, 0, 0, 0, -1)`. Taxes,
mixed baskets, split shipments and calendar adjustments are outside the model.

## Workloads and checks

`cases(seed)` returns an ordinary stream and an adverse stream, each paired
with an empty requests tuple. The ordinary stream simulates 256 visits to a
48-item catalogue. Half the draws favor eight popular items. Shoppers often
order a single unit and usually choose standard delivery. About one third of
visits request another quote with the opposite priority. The adverse stream
models a catalogue refresh of the same length with two fresh offers per row,
quantities from 1 to 15 and uniform choices of service and priority.

`compute` evaluates eligible offers one at a time through integer indexing.
The handwritten baseline `special` unpacks both offers and branches once on
service. Both preserve order and duplicates and use constant auxiliary space
per row. The baseline materializes the entire result tuple in one pass.

Run `python3 -B check.py` here with Python 3.10 or later. Checks compare both
implementations to an independent reference on seeds 1 and 2, reordered
streams and boundary cases covering stock, discounts, fees, ties and missing
services.
