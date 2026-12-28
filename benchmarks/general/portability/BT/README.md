# Export a manufacturing order status page

The order register and the operation schedule are separate. Each line of
an export needs a pointer to the next scheduled operation for that order.
An order awaiting materials still gets a line, with no operation attached.

A job is a pair of tuples containing the schedule and the order numbers
on one complete page. Each schedule row contains the planned start in
production minutes from shift start, order number, station number, unit
quantity and duration in minutes. Rows are sorted by start, then order
number. The same order can have several remaining operations. The search
key is the order number already on the operation ticket.

For each requested order, return the zero-based position of its first row,
or −1 if absent. The result is a tuple in page order. Repeated requests
keep their positions. For example, schedule order numbers 84, 62, 84 give
positions 1, 0, −1, 0 for a page requesting 62, 84, 91, 84.

## Synthetic schedules

Each snapshot has 288 order headers. One of 16 rush orders and 32 regular
orders await release. The other rush orders enter the first station at
the opening shift. Regular orders become available from the next shift
onward and can already be partway through the route. The generator assigns
each batch to consecutive stations through station five, respecting one
queue per station, setup and processing time, and a five-minute transfer.

* The ordinary export covers all 48 headers on the register page containing
  a selected hold. Schedule positions can be spread across shifts.
* The adverse export covers all 16 rush headers in priority order. Most
  first operations occur near the front. Building an index for the whole
  schedule can do unnecessary work for this short page.

The snapshots omit downtime, split batches and rescheduling during export.
A missing row alone gives no reason for the absence in a live plant.

## Baseline and checks

The baseline builds a dictionary during each export. Traversing the rows
backwards lets an earlier occurrence overwrite a later one. It looks up
each page entry with a default of −1. For N schedule rows, U distinct
orders and Q requests, expected work is O(N + Q) and auxiliary storage is
O(U) beyond the result.

Run `python3 -B check.py` here with Python 3.10 or later. The checks compare
both pages for seeds 1 and 2 against a forward scan. A separate schedule
covers simultaneous starts, repeated and missing orders, and a first match
at the final row.
