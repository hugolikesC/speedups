# Refill picking shelves from department stock

Each department has its own backroom. A count sheet has one line per department and item. Plan a transfer to the picking shelf for each line, preserving sheet order. The two identifiers let a clerk match the result to the sheet. Each line draws from a separate stock balance.

## Transfer rule

Each row contains ten nonnegative integers below 2³⁰.

| Positions | Fields in order | Condition |
| --- | --- | --- |
| 0, 1 | Department, item | Unique pair on the sheet |
| 2, 3 | Shelf count, inbound units | Inbound stock is still in transit |
| 4, 5 | Reorder point, target | Target exceeds reorder point |
| 6, 7 | Backroom stock, held units | Held units cannot exceed stock |
| 8, 9 | Units per carton, permission to split | Positive size, 1 allows splitting and 0 forbids it |

Inbound units have already left the backroom. If shelf count plus inbound exceeds the reorder point, return three zeros. Otherwise request enough units to reach the target. Protect held stock and ship the largest feasible amount without exceeding the request. Use as many full cartons as possible. If splitting is forbidden, leave any remainder in the backroom.

Each answer gives full cartons, loose units and unmet requested units. For example, three on the shelf and two inbound meet a reorder point of five. A target of twelve creates a request for seven. With eight free units in cartons of four, splitting yields one carton, three loose units and no shortage. Sealed cartons leave three units unmet.

## Data and checks

`cases(seed)` uses a local random generator and returns two 384-line sheets, each with an empty request tuple. Six items recur across 64 departments. Usage and carton sizes set the reorder points and targets. Stock, commitments and counts vary. Two items require whole cartons.

The ordinary sheet samples shelf counts from empty to target and sometimes has a carton in transit. The adverse sheet models a shortage report. Every shelf is at or below its reorder point with nothing inbound, so every line requires a pick decision. The two sheets share policies and backroom balances and represent separate scenarios.

`compute(row)` plans one line. The baseline `special(rows, requests)` unpacks records in a single loop and builds the complete tuple in that call. Run `python3 -B check.py` to compare both against a search over legal shipment quantities for seeds 1 and 2 and a separate boundary grid. The model omits shared inventory allocation, travel routes and picking costs.
