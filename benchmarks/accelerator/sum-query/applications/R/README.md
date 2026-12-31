# Monthly cafeteria bundles

A cafeteria offers 20 service days per subscription. Customers choose a main course rotation, a side rotation and a drink rotation independently. Every combination qualifies for one monthly discount of 300 cents.

Each row gives the daily price, monthly ingredient cost, monthly kitchen labour cost and survey votes for that rotation. All money is in cents. More featured dishes generally increase costs. Preparation time is costed at 40 cents per minute.

The query sums monthly contribution after the discount, weighting each bundle by the product of its three vote counts. Divide by the product of the three category vote totals to estimate contribution per subscription in cents. This assumes independent preferences and omits fixed overhead, waste and capacity limits.

Run `python3 -IBS -bb check.py` to compare syntax and small invoices. The largest input is generated only.
