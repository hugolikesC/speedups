# Parcel consolidation quotes

A dispatch desk considers wrapping several parcels for one address in
an outer carton. Each bundle records the parcel count, combined mass,
cost of separate postage and padding cost per parcel. A carton qualifies
when its payload limit covers that mass. The carrier tariff must match
the carton's size band.

Prices are cents and mass is measured in units of 100 grams. Freight
includes the carton's own mass. The consolidated bill also includes
the carton price, booking fee, padding and handling per parcel.

The query sums separate postage minus consolidated cost across eligible
quotes. Negative differences mean consolidation costs more. Duplicate
offers count separately. This describes alternatives and cannot predict
realised savings after choosing a carrier. The model assumes one delivery
zone, compatible parcel shapes and no additional freight surcharges.
