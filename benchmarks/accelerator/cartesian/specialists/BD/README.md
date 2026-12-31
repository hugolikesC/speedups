# Lighting kit costs across reservation scenarios

This specialist accepts BQ’s fixed cost formula without inspecting `expr`. The first four tables have these fields in order.

- Bookings contain kits K, days D, stops and kilometres.
- Inventory contains ready kits, standby kits, daily cost and preparation cost.
- Suppliers quote first day, extra day, inspection and inbound delivery.
- Carriers quote dispatch, per kilometre, per stop and per kit.

Let O equal ready plus standby. Inventory costs O × D × daily plus standby × preparation. Supplier cost is inbound plus (K − O) × (first + inspection + (D − 1) × extra). Transport doubles dispatch and the three usage charges for the return journey.

Across B bookings and I inventory rows, total shortage is IΣK − BΣO. Charge extra days on IΣ(KD) − ΣD × ΣO minus that shortage. One scan per table preserves correlated products. Each cost is multiplied by the sizes of omitted tables. Empty inputs give zero and duplicates count separately.
