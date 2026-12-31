# Billing temporary parcel storage

A depot releases parcels each morning after three nights. The first night is included, the second costs 35 cents and the third costs 65 cents. One tick covers morning collection through the next overnight bill.

The three holding counts record parcels that have spent one, two or three nights. After collection the remaining groups advance together and today's intake enters. The ledger tracks released parcels, occupied parcel nights and cents charged. Intake grows by a fixed number of parcels per day. The model assumes available space and punctual collection.

After t days, arrivals total t times initial intake plus growth times t(t−1)/2. Only the latest three batches remain. Each completed parcel contributes three nights and 100 cents. Including at most 8,540 opening parcels, these quadratic bounds keep both generated balances and unit-input transformation columns within 107 bits through 10¹⁵ ticks.
