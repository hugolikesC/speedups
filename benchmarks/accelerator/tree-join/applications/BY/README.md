# Matching parts for fan assembly lines

Each ticket specifies a line, fan model and finish. The model selects
compatible housing and motor batches. A housing requires a gasket matching
its rim, and a motor requires a lead matching its plug. The finish selects
a coating batch. Extra lots offer alternatives. A pending custom finish
has no matching coating and excludes that ticket.

Group complete choices by assembly line. Count every combination, including
identical lot records. Multiply the signed ticket quantity by each lot's
number of picking options. Cancellations subtract from the total. Held
lots contribute zero weight but still count.

Every link offers at most three matches, bounding the count by 243 per
ticket. At most one ticket per four needs a pending finish. Except in a
single-ticket run, every model has at least two housing lots. Together
these rules guarantee at least as many complete choices as tickets.
The model ignores competition for finite stock.
