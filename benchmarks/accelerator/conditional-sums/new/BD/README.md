# Weekly inventory targets for a seasonal product

A retailer sets an opening stock target each Monday. Week x starts at zero. The target equals forecast cases per week times the desired weeks of cover. Adding those targets gives case-weeks of planned shelf and storage use. Sales and replenishment quantities are outside this calculation.

A seeded calendar places a demand peak between 42 and 64 percent of the planning horizon, rounded down. Each seasonal score subtracts the squared distance from that peak from a squared radius. The busy tier includes its boundary weeks. Only weeks strictly inside the narrower radius receive the rush forecast. During a delivery slowdown, both endpoint weeks qualify for extra cover.

The checker reconstructs the three intervals and counts their intersections. A very long horizon stretches this single season to exercise integer arithmetic. Actual inventory, stockouts and repeated annual cycles are omitted.
