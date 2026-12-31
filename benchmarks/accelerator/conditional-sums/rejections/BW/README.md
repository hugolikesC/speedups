# Counting orders and packs

In the order examples, `overcount` exceeds the session limit by one. `missingrate` omits the sale price even though the short run never reaches it. `sparequantity` supplies an unused quantity. `doublestop` multiplies the range stop by units already priced in each order.

In the pack examples, `flagpacks` uses a Boolean quantity. `manypacks` exceeds the ordinary integer limit by one. `widecoef` exceeds the separate quadratic coefficient limit by one. `sharedname` repeats the linear coefficient as the constant, violating the three distinct names rule.

The corrected order schedule charges three sale orders at 14 cents and four regular orders at 29 cents. The pack schedule charges a flat price at indices one through four inclusive. Four packs per session yield 416 cents.
