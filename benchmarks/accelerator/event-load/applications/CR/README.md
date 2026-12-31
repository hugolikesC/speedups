# Apartment laundry bookings

A property manager wants to know how long laundry reservations commit each level of electrical capacity across a portfolio. Each booking reserves a fixed number of watts from its start until its release. Actual consumption can fluctuate during a cycle.

Each building contributes a week of bookings for three washer and dryer pairs. Evening sessions run daily. Weekends have busier mornings. Washes last 35 to 60 minutes and reserve 450 to 1,700 watts. Three quarters of residents also request a dryer. Drying can overlap the next wash, but each appliance serves one booking at a time. Sessions end by 10 pm.

The seed controls the schedule and export order. The export stops after n bookings, possibly midweek. Each reporting tick samples the midpoint of its share of the week. Coarse grids can miss short cycles. The direct control uses a dense array of wattage changes and suits short grids only.
