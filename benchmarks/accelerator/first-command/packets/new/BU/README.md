# Comparing town bus service plans

Each dispatch board describes a proposed service day. The invoice matches duties to tariffs and totals circuit charges, kilometres and driver minutes in cents. The first duty covers the featured route. A second calculation totals scheduled ride seconds for one passenger between every pair of stops in the outbound direction. Passengers experience dwell time only at intermediate stops.

Route queries follow outbound and inbound calls, sometimes starting on a depot approach. Each departure contributes a signed change in lateness in seconds. The dispatch calculation rotates buses through a queue. A returning bus inherits its previous deviation plus the circuit change and a repeating traffic adjustment. The last field accumulates departure deviations.

Boards shuffle their four jobs independently. Every eight consecutive jobs contain a complete board. The synthetic plans assume steady running times and ignore passenger capacity, breakdowns and driver changes.
