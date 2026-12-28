# Chair rental previews

Each edit to an event booking produces a complete availability and price
preview. A row describes one chair model at one depot over a seven-day
calendar. Chairs are interchangeable. A preview never reserves inventory.

## Contract

`cases(seed)` supplies an ordinary stream and an adverse stream. Each
payload is a tuple of rows paired with an empty request tuple. All rows
are tuples of 20 nonnegative signed 31-bit integers. Prices use cents.

| Zero-based index | Meaning |
|---|---|
| 0–6 | Chairs already booked each day, at most the serviceable stock |
| 7 | Serviceable stock throughout the week |
| 8 | Requested chair count, positive |
| 9–10 | Start day from 0 through 6 and positive duration in whole days, ending within the week |
| 11–12 | Daily price and weekly price cap per chair |
| 13 | Delivery selected, 1 for yes and 0 for pickup |
| 14–15 | One-way distance in whole kilometres and positive chairs per vanload |
| 16–17 | Fixed fee per load covering both visits and rate per kilometre |
| 18–19 | Setup selected, 0 or 1, and setup fee per chair |

`compute(row)` returns six integers in order. They give chairs available
throughout the rental, shortfall, hire, transport, setup and total price.
Availability is the smallest number of free chairs on any selected day.
If the order cannot be filled, all four prices are zero.
Hire uses the lower of the daily total and the weekly cap per chair.
Each vanload requires two return trips, one for delivery and one for
collection. Pickup ignores transport and any retained setup selection.
Only the listed charges apply.

For example, suppose the depot has 120 chairs and the three selected days
have 35, 50 and 40 chairs booked. The depot can supply up to 70 chairs.
Hiring 60 at 150 cents a day capped at 600 per chair costs 27,000.
Two loads of up to 50 chairs cost 9,000 in transport at 2,500 per load,
10 km each way and 50 cents per kilometre. Setup at 75 per chair brings
the total to 40,500.

## Workloads and checks

Each stream follows 20 enquiries with 9 to 14 previews apiece. The
ordinary stream keeps the same listing while the user changes quantities,
dates, pickup, delivery or setup. The adverse stream keeps the event
options while the user switches among supplier listings with new calendars
and rates. Both begin each enquiry with the same quote. A local seeded
generator creates reservations and rates. No live bookings are involved.

`special(rows, requests)` reads each preview independently in order,
using a direct lookup for one day and a built-in maximum over a short
tuple slice otherwise. Both implementations examine at most seven calendar
entries per row. Neither retains a lookup table between calls.

Run `python3 -B check.py` here on Python 3.10 or later. The checks compare
both paths against independent recomputation, including every date window,
load boundaries, sellouts, duplicates and reversed streams.
