**Exact joins with large products and small residuals**

These eight cases test how a join engine carries exact integers through
multiplication, aggregation and subtraction. At the 64-bit boundary a
wrapped product can become zero. The deepest expression raises a field
to its 48th power. Two opposite inputs of magnitude one million then
give a positive total of twice ten to the power 288.

A floating accumulator can lose the unit between opposite 31st powers.
That changes a group total from minus eleven to zero. A different group
really does sum to zero and must remain present. Other cases exercise
strict and inclusive boundaries, subtraction of excluded keys, correlated
fields, cancellation across 64 expanded terms and duplicate rows on
independent branches.
