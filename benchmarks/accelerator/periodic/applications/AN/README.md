# Budgeting for a van’s service contracts

One tick is a week on an eight-week delivery route. The state records the odometer, the readings last billed by the workshop and tyre provider, cumulative payments and the maintenance reserve. Distances use whole kilometres and money uses cents.

Every kilometre adds a fixed deposit to the reserve. The tyre provider invoices in weeks three and seven. The workshop invoices in week five. Each charges a fixed fee plus its rate times the difference between the closing odometer and its previous reading. Each bill updates that reading, increases payments and reduces the reserve. Payments plus reserve therefore increase only by deposits.

Both readings refresh within a period. The linear part of the period map consequently satisfies A² = A, so later periods add a constant vector. Growth is linear. The model keeps rates fixed, allows a negative reserve and excludes breakdowns and unscheduled mileage.
