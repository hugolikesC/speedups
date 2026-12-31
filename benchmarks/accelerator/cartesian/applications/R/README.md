# Allocating tour seats across ticket categories

A coach operator compares fare proposals for a schedule of departures. Each departure records vehicle capacity, seats withheld, cost per rider and fixed trip cost. Money is in cents.

For each four departures, rounded up, generate one synthetic mix of 100 riders across adult, child, concession and pass tickets. Each group of sixteen departures adds one fare card with prices or reimbursements in that order.

Every departure uses every mix and card. Allocate all available seats in the mix proportions, deduct rider costs and charge the fixed cost once. Divide the sum by 100 times the number of mixes times the number of cards for average schedule margin in cents. This assumes full occupancy and ignores price effects on demand.

Run `python3 -IBS -bb check.py`.
