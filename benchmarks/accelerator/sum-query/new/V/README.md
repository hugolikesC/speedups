# Food truck serving rates at festival stops

A dispatcher compares meal capacity with demand. All rates are meals per
quarter hour. Stops record the zone, minimum advertised rate, duration in
quarters and preorders. Trucks record their advertised rate, kitchen layout
and starting stocks of hot and cold meals. A truck qualifies at or above
the minimum.

Each drill for that layout records separate rate losses from packing and
payment, then a setup delay in quarters. Each forecast for the zone gives
single diners and pairs arriving per quarter, then the size of one visiting
group. Everyone orders one meal. Demand continues during setup.

The result adds spare meals minus unmet orders across every qualifying
combination. Each scenario counts once, so opposite margins can cancel.
This comparison assumes interchangeable meals and constant rates after
setup. It ignores waiting times and competition between stops for trucks.
