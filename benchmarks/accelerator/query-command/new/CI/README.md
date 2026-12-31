# Repricing phone case finishes

A workshop compares archived orders under alternative coating quotes and machine tariffs. Each batch specifies a finish family, saleable cases, test shells and layers per shell. A matching family quote charges for each layer, one primer application per shell and one mixing fee per batch. Test shells receive the same finish as saleable cases.

A machine profile specifies its class, seconds per layer per shell, setup seconds and cleanup seconds. A tariff for that class charges for every second of machine time and adds a booking fee less a rebate. All charges use integer cents.

The total sums costs across all compatible scenarios. Repeated observations contribute separately. This gives the numerator for mean scenario cost. The model assumes each finishing line can handle every coating and ignores scheduling, stock limits and the age of quotes.
