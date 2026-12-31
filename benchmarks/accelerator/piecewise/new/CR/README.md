# Staggered supplies for a bookbinding workshop

A workshop prepares a growing run of binding kits. Shift zero supplies the opening order and each later shift adds one kit. The total covers board pairs, endpapers, thread and a printing plate, in integer cents. The seed sets the opening order, prices and delivery dates.

The board supplier discounts a whole shipment when earlier shipments cover at least half the planned kits. With b opening kits, twice the quantity delivered before shift x is x times (2b + x − 1). The order that first crosses halfway still pays the standard rate.

Illustrated endpapers replace plain ones between two inclusive dates. A quadratic with those dates as roots selects that interval. Making the plate costs a single fee on its first day. A separate spool delivery replaces precut thread with cheaper lengths.

The direct loop tracks deliveries incrementally. An empty schedule costs nothing. The model assumes exact consumption and unlimited capacity. Very long schedules test arithmetic beyond practical production volumes.
