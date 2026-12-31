# Jumping to a van’s last service readings

The eight-week route bills tyres in weeks three and seven and the
workshop in week five. Each provider charges a fixed fee plus a constant
rate per kilometre since its previous reading. Adding consecutive
invoices cancels every intermediate reading. Only the initial reading,
last billed reading and invoice count matter.

Eight prefix distances locate the closing odometer and each last
service. A provider keeps its initial reading until its first invoice.
The calculation credits each full route with one workshop fee, two tyre
fees and both mileage charges. A correction accounts for initial mileage
and the unfinished route. Deposits increase the reserve and payments
reduce it.

A route covers at most 9,590 kilometres. Its recurring bill is at most
110,400 cents and its net reserve gain at most 12,680 cents. Through
10¹⁵ weeks only total payments risk signed overflow. Above 2⁴⁶ routes
the product uses arbitrary precision. Work and storage stay bounded for
these fixed schedules and input limits.
