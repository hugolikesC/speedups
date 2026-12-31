# Estimating squared table tennis hire charges

A sports centre estimates the second moment of equipment charges for a booking. Each booking profile gives the number of half hours, players, tables and recorded visits. Each table hosts singles or doubles. The group selects one bat model, one ball pack type and one scoreboard option. Each catalogue row gives an ID, fee in cents, refundable deposit and selection count.

Each player hires a bat and each table hires a scoreboard per half hour. Keeping score by hand costs nothing. Each table buys one pack of balls per visit. Deposits are excluded.

The sum weights each squared bill by the product of the four frequencies. Divide by the product of the four frequency totals for the second moment in squared cents. Subtract the squared mean bill to obtain the variance. The model assumes independent choices and ignores stock limits and discounts.
