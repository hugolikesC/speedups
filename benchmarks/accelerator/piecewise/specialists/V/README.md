# Counting bank-nights for the sculpture walk

One bank of lights operating for one night contributes one bank-night.
The first t nights contribute t(t+1)/2 bank-nights until every bank
opens. Each later night adds the full bank count. Subtracting two
prefix totals gives the bank-nights in any date window.

Each calendar quadratic has integer roots. Its discriminant is the
squared distance between the dates. Both dates count, even when they
coincide. Winter starts during the festival and ends no earlier than
the festival. Their overlap therefore runs from the first winter night
through the last festival night.

The bill charges normal hours throughout, then extra hours during the
festival. Both charges include the winter premium where applicable.
If all banks open by the first festival night, window lengths suffice.

The calculation uses a fixed number of integer operations. It assumes
this opening pattern, calendar order and constant power per bank.
