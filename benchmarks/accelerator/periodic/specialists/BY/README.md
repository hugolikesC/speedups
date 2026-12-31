# Jumping to a packaging line balance

The six carton counts are rack stock, staged empties, book stock, dock stock, shipments and recorded losses. One tick is a shift. The specialist assumes the supplied morning, afternoon and night rules. It reads all quantities from the schedule and accepts arbitrary signed opening balances.

Morning delivery equals the three staging issues combined. Every full day therefore restores the opening rack. At night the last issue becomes the staged stock, book stock becomes rack plus that issue, and dock stock equals the good packs from afternoon and night. These four closing balances repeat after the first day.

The first reconciliation posts the opening book discrepancy plus daily damage. Later reconciliations post daily damage alone. The first truck collects the opening dock balance and the good packs from the opening stack. Each later truck collects the repeated closing dock stock plus the regular morning output.

Counting pickups and reconciliations gives both cumulative totals directly. Separate formulas cover each partial day and the initial shifts before reconciliation. Operation count and temporary storage are constant. Integer sizes grow with the horizon.
