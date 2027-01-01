# When the rate and the number of boxes both change

A supplier packs orders into boxes that hold five items. Orders grow from nine items on the first day to thirteen on the fifth. The first two days cost ten units per box. After that, each box costs twelve. Any order that needs three boxes also incurs a flat fee of five. The resulting bills are 20, 20, 41, 41 and 41. A ten-line loop can easily find the total of 163.

The same rule can be expensive to apply across a much longer run. The daily item count changes at one rate, whole boxes arrive in steps, and the price can depend on both. One earlier calculation could handle changing prices at particular dates. Another could sum a charge involving a rounded quantity. Combining them requires care at the dates and quantities where the bill changes.

## Work out which rule applies

The program calls the day number x, starting at zero. The number of boxes is y, the floor of (x + 13) / 5. Adding four to the original count of nine before dividing rounds up to a whole box. In the general version the numerator can have a signed slope and offset, and the divisor is a positive integer.

A rule tests a linear or quadratic expression in one of the two variables. For example, the test for the fee asks whether y minus three is at least zero. A quadratic can turn an adjustment on inside a band and off outside it. An equality might pick just one day, an entire plateau of values or no days. The solver uses integer square roots and exact division to find positions at which an answer can change.

A test on a rounded value has one extra step. Find the first day that reaches each threshold. A rapidly changing quantity can skip a whole band, putting its start and end on the same day. Those switches cancel. A decreasing quantity needs the reverse ordering. A constant quantity lets the program decide the entire branch once.

## Pay only for a change

Between successive switches the active charge is a polynomial in x and y of total degree at most three. Suppose a charge A applies up to a boundary and B applies afterward. One way to work out the bill is to sum B everywhere and add the sum of A minus B up to the boundary. Extending that idea to many changes requires just one prefix calculation for each change in the polynomial. An isolated exception can often be corrected with a single value.

All 24 methods matched 3,072 examples each. A separate checker looked for sign changes by searching monotone intervals. It recovered the polynomial by evaluating ten points and used another arithmetic routine to sum it. The comparison covered negative slopes, exact roots and values near the limits. The program accepts at most 79 expression nodes and 18 levels.

## What a caller saves

On 24 additional applications at 200,000 positions, the selected calculation averaged about 23 and 20 microseconds on two passes. Ordinary loops took 1,302 and 1,278 times as long. Moving to a quadrillion positions still took about 24 and 22 microseconds. These costs exclude input checks. Methods written specifically for each application beat the general method on all 24 large examples in both passes.

The checked public call took about 40 and 30 microseconds at 200,000 positions. Starting a new Python interpreter, reading JSON, checking every node and printing the answer narrowed the advantage to between 1.23 and 1.62 times. At one million positions that range increased to 2.37 through 3.78 times. At eight positions the ordinary loop was usually the better choice. These figures came from one Apple Silicon Mac, with both empty and prepared bytecode directories. Installation was outside the clock.

The number of positions alone is a poor guide to the cost. The work follows the number of thresholds, the complexity of the polynomial and the integer divisions needed to sum it all. No earlier order history is required.

[Calculation results](RESULTS.md) · [First answer](interface/RESULTS.md) · [Using tiered charges](../../../docs/tiered.md)
