# Pricing furniture shipments without expanding the join

This control computes the fixed integer shipping total. Deliveries match tariffs by zone and order lines by order ID. Lines match cartons by product. Every matching combination contributes, including duplicates. The lift field enters as one minus its value even outside the usual zero and one settings.

For each zone, count tariffs and sum their base, weight and stair rates separately. Each delivery folds its stair charge into the base. For each order, accumulate the number of delivery and tariff pairs, their combined charge per carton and their combined rate per kilogram.

For each product, sum carton copies, billed kilograms and material costs, weighting the last two by copies. An interrupted run resumes the stored totals when the product reappears. Copies can cancel while kilograms remain.

Each line pays materials and wrapping once per matching pair. Add the combined charges for its cartons and kilograms, then multiply by units ordered.

With expected constant time dictionary operations, work is linear in total input rows. Temporary storage grows with distinct zones, matched orders and products. Each call starts fresh.
