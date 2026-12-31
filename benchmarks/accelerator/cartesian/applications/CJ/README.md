# Inventory exposure at delivery

A store compares reorder quotes for one product. Each stock snapshot records units on hand, reserved units, daily demand and a target of one to three days of demand. Each delivery window specifies a promised day, a later day and their probabilities in whole percentages. Quotes include carton count, units per carton, price per carton and freight in cents. Larger orders can earn discounts.

At each arrival date, subtract reservations and accumulated demand, then add the shipment. Charge one cent per squared unit of deviation from target. The score adds purchase and freight costs to this expected penalty in hundredths of a cent.

The sum covers every combination. It assumes constant demand, backorders and independent tables. It does not select an order.
