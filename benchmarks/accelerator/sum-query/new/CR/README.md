# Measuring the backlog of clothing orders

A retail planner wants to distinguish a brief surge in orders from a persistent backlog. The result counts garment-days. Ten garments outstanding for three trading days contribute thirty. Dividing by the season’s trading days gives the average outstanding quantity.

Each order records its number, assortment code, branch count and packs per carton. A size line gives the assortment code, size code and numbers of tops and bottoms per pack. Several orders can use the same assortment.

A change lists the order number, effective week and cartons booked and delivered per branch. Each change affects that week and every later week. The calendar lists week number, scheduled weekdays, weekend trading days and exceptional closures to subtract.

The model assumes identical allocations across branches and applies all movements before weekly trading starts. It cannot distinguish deliveries within a week.
