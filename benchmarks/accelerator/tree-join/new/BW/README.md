# Cooking class inventory review

A cooking school reviews a proposed schedule against a single stock
snapshot. Each class selects a menu, with popular menus repeated more
often and extra classes on weekends. A menu lists practical steps. Each
step needs one ingredient and a compatible utensil type. Several steps
can use the same stock. Repeated steps count separately.

The report groups options by weekday. One option combines a class, a
step on its menu, a matching ingredient lot and a matching utensil.
The score multiplies teams by portions per team. Approved lots add that
amount and rejected lots subtract it. Pending lots and unavailable
utensils score zero but remain in the count.

A class has at most eight steps, each with up to four lots and eight
utensils. Small inventories cap choices to fit the input size. This
review ignores depletion, equipment conflicts and the timing of deliveries.
