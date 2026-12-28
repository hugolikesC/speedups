# Rainwater storage at cleaning depots

This application uses the exposure operation from trial AA to estimate
water left at 12 reporting sites after 240 days. The ordinary case uses
120-litre barrels. The adverse case uses 2,000-litre storage tanks at the
same sites with the same starting fill percentages, weather and demand.
More storage can preserve the effects of earlier deposits and withdrawals
for longer. Searching for a point where earlier history stops mattering
can then add work.

## Mapping the inputs

Each site has a ten-square-metre collection roof. A request contains the
site's index in a six-by-six grid and an initial inventory in whole litres.
The model assumes a dry day before the season. A wet day has probability 25 percent
after a dry day and 55 percent after a wet one. On wet days the peak
rainfall is 1 to 10 millimetres. Local intensity decreases with grid
distance from a randomly chosen peak.

Each row contains negative cleaning demand, potential collection at the
peak in litres and 36 intensity bytes. A site collects the peak volume
times its byte divided by 255, rounded to the nearest litre. Cleaning demand
is 8 to 16 litres per day at each site. The model settles the net
balance once per day, clipping it to zero and tank capacity. It discards
unmet demand and overflow. There is no transfer between tanks. Each
request returns its final balance in input order. The data are synthetic
and the model omits intraday effects and collection losses.

## Specialist

For each distinct site, scan days in reverse. Represent the processed
suffix by a net change and the final balances reachable from an empty and
a full tank. For any initial inventory, add the net change and clip to
those two endpoint balances. This rule holds for the empty suffix with
zero change and endpoints zero and capacity.

To prepend a day, add its change to the suffix net. The new endpoints
are the new net and capacity plus the new net, each clipped to the old
endpoints. This works because any input below zero or above capacity
would already map to the respective suffix endpoint. Once the endpoints
agree, earlier days cannot affect that site's final balance. Different
sites may reach this condition on different dates. The specialist keeps
one summary per requested site for this call. In the worst case it reads
every day for every distinct site and still pays for the endpoint tests.

Run `python3 -B check.py PATH/TO/trial.py` with Python 3.10 or later.
The checks compare full ordered values and types, including a separate
forward balance calculation, short exhaustive histories and repeated
site requests. The other two AA operation codes use ordinary forward
replay in the specialist.
