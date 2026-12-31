# Barcode scans for warehouse bin checks

A stock auditor scans the location label of each bin, then one label per carton or pallet. Even an empty bin costs one scan. Given a starting bin and a number of inspections, the forecast returns the next bin to check and the total number of scans. Repeat visits count again.

Each zone has a separate inspection circuit. Floor bins follow the aisles in alternating directions to reduce backtracking. An audit that begins in reserve storage works down a stack to the corresponding floor bin and continues around the circuit. Two stacks can feed the same floor bin.

Requests start at aisle entrances or individual locations. Changing the forecast horizon leaves those starts and the warehouse unchanged. The model holds stock levels fixed. It measures scanner workload and excludes walking time, restocking and retries after unreadable labels.
