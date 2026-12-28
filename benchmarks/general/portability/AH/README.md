# Starting bins for warehouse transfers

A warehouse planner checks transfer lines against a snapshot of pickable
stock. Each row holds the aisle, bay, shelf level, item code and number
of available cartons. All five fields are integers. Locations are numbered
from one. Every listed bin has at least one available carton. Row order
is the configured picking order.

Each request is the item code on one transfer line. Return the zero-based
index of the first bin carrying that code, or −1 if none is listed.
Repeated lines keep their order and can point to the same bin. This
lookup identifies where to start picking. It makes no reservations and
does not determine whether an entire shipment can be filled.

## Workloads

Both jobs use the same 1,024 bins in 16 aisles. Each aisle has 16 bays
and each bay has four shelf levels. Of 840 catalogue items, 800 are
stocked and 224 of those occupy two bins each. Each bin has 1 to 24
cartons. A local seeded generator shuffles the item assignments and
transfer lines using separate draws.

* **Ordinary** covers eight stores requesting eight items each from a
  common assortment of 16 high-volume products. Two stores each have
  one line replaced by an unavailable item.
* **Adverse** covers a one-off relocation with 64 distinct lines. The
  older manifest includes eight items with no available bin. There are
  no repeated lookups to reuse.

## Baseline and checks

The projection reads the item code directly. The baseline builds a set
of pending codes for each call and walks bins in pick order. It records
each first match and removes that code from the set. A final pass over
the original requests restores duplicates and order. The scan stops
when all codes are found. A missing code requires visiting every row.

For N bins and Q lines, expected work is O(N + Q) with ordinary integer
hashing. Auxiliary storage is proportional to distinct requested codes.
All setup and output construction occur within the call.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks compare results with a separate first-occurrence search and
cover duplicate bins, boundary matches and missing items.
