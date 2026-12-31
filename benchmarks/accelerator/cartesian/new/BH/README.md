# Choosing festival booth storage

A vendor delivers stock in standard totes, withdraws some for display at opening and more for a restock, then returns unsold totes at closing. Final collection empties the depot. Schedules give whole hours since delivery and allow overnight storage at either end.

One offer charges per occupied tote-hour plus a fee for each tote entering or leaving. A reservation covers storage for the event and discounts each transfer. Both prices use integer cents.

The result sums metered cost minus reservation cost across all combinations of manifests, schedules and paired quotes. A positive total favors reservations on average with equally weighted scenarios. The model assumes independent scenario sources, sufficient space and no minimum charges or volume tiers.
