# Route totals for print queues

This solver fixes the five print tables and their join columns. It groups trays by printer and extends each matching bin into a stock summary. Each recipe pairs that stock with workers from its rendering profile. A job then needs one layout lookup to add its contribution to the queue.

Independent choices multiply their counts. Distributivity also lets us multiply their signed weight sums. Alternative rows add both quantities, so duplicate entries retain their multiplicity and a zero total never removes a valid queue.

If workers, bins and trays each have constant weight, every route carries their common product. The solver checks every weight before using counts alone for those tables and applying the product at the end. The check adds work if a late row differs. Dictionary storage grows with distinct keys.

Run `python3 -IBS -bb check.py path/to/workload.py` with the print application.
