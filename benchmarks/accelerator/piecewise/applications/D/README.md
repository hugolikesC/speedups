# Invoice discounts on cumulative label output

A printer invoices a fixed plan of n shipments in integer cents. The first shipment contains 20 to 55 cartons of labels. Each later shipment adds one carton. The seed sets the starting quantity, three unit prices and a handling charge for shipments below 48 cartons.

A shipment earns the first discount when cumulative output including that shipment reaches both 250 cartons and one fifth of planned output. The lower bulk price requires 1,000 cartons and three quarters of the plan. The best qualifying rate applies to every carton in the current shipment. Earlier charges stand.

For starting quantity s, twice the cumulative count through shipment x is (x + 1)(2s + x). Comparing this quadratic with twice each rounded-up target avoids fractional cartons. The direct loop instead adds shipments as it goes. The schedule assumes no returns or plan changes. Very large plans test arithmetic limits.
