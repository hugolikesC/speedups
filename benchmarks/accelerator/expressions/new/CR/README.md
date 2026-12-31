# Comparing studio offers for ceramic kiln runs

A ceramics cooperative wants to compare fixed booking offers against past firing bills. Each offer lists an ID, a time limit in minutes, a flat energy rate and a booking fee. Each firing records its original price card ID, duration in minutes and separate peak and off-peak meter readings in watt-hours. Each price card lists its ID, peak rate, off-peak rate and fee. Rates are cents per kilowatt-hour and fees are cents.

An offer covers every firing that fits its time limit, including an exact fit. Each firing uses its own original price card. For each qualifying offer ID, report the number of covered firings and total savings in thousandths of a cent. Negative savings mean higher costs. Compare coverage alongside average savings per covered run.

The synthetic model assumes compatible kilns and unchanged electricity use. It ignores scheduling conflicts and leaves individual bills unrounded.
