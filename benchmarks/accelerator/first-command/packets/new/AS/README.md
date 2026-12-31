# Morning deliveries from a wholesale bakery

Each dispatch sheet covers one van round serving up to 18 cafés. Each successive stop receives one additional full tray. The packing list can arrive in any order.

The packing calculation matches product codes to find total grams, including loose goods, tray weight and wrapping. The route plan totals tray-seconds aboard until delivery. Planned leg times change by a fixed number of seconds per stop.

The same tray count starts a repeating dispatch schedule. Each morning the oldest batch returns as clean trays leave. The inventory report separates clean stock from batches still out. A driver can also start at a loading bay or mid-route and request a destination and accumulated seconds ahead of or behind schedule.

The model assumes trays return after one to four days and delays repeat. Sheets shuffle the four requests independently. Run `python3 -IBS -bb check.py` for reproducible checks.
