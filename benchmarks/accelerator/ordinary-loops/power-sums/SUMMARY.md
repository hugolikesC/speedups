# Why a billion is an awkward starting point

A recording device checks one possible timing error at each tick. It squares the distance from a target and adds the results. Start the sweep at zero and the charge is a small polynomial. Start a billion ticks away and the work looks almost identical. The earlier engine could skip the first loop and still walk the second one.

The problem appeared in 22 of 178 examples with known answers. We had collected those examples to check that a change for small calls would never send a huge job through the original loop by mistake. The change passed that test. The previous version also missed the same 22 opportunities. All 22 ran into a limit on the coefficients of a formula.

To see why, number the visits starting at zero. If the first position is a and the target is b, the error on visit x is a plus x minus b. Its square has a constant term equal to (a − b)². The formula reader allows coefficients up to a million in magnitude. Even a distance of 1,001 is enough to cross that line.

Version 0.41 keeps the formula interface as it was. For ordinary integer loops it adds another way to calculate a total. Once the engine has checked the source, the loaded function and the arguments, it can try a separate calculation for polynomial charges. It keeps a coefficient for each pair of powers of the two positions. Adding charges combines matching pairs. Multiplying them adds the exponents and multiplies the coefficients. The highest total degree allowed is twelve. At most 91 different pairs can fit.

The useful identity comes from subtracting consecutive powers. Add the difference (x + 1)³ − x³ over a whole range starting at zero. All the middle cubes cancel. The result is the cube of the number of positions. Expand each difference and it is three times the square of x, plus three times x, plus one. We now know how to get the sum of squares from the count and the sum of positions. The same idea gives each higher power from earlier ones.

A rectangle adds one more observation. When the two directions are independent, a product of a power of the row and a power of the column sums to the product of two separate totals. The calculation depends on how many powers occur and how large the integers grow. It can handle a trillion positions without taking a trillion steps.

All 22 earlier misses now matched their known answers. We also wrote 24 programs for this type of arithmetic and had a second contributor solve each one independently. With imports ready on one Apple Silicon Mac, the ordinary loops at size 200,000 took 37.76 to 62.62 times as long in total as creating an engine and making one call. Every program in this targeted set qualified. That tells us little about how common the pattern is in other software.

The practical gain depends on when the clock starts. Starting a fresh interpreter with prepared bytecode cut the advantage to 1.34 to 1.40 times. With an empty bytecode directory the comparison ranged from 0.99 to 1.08. We required more than 1.10 on both passes. At size eight a direct call won easily. The independent formulas also beat the engine overall at size 200,000. Their authors had already done the work of finding an identity for each problem.

At a trillion positions or cells the engine averaged 403 to 445 microseconds after imports. The specialists averaged around two. We checked the answers independently and did not run an ordinary trillion-step loop. Those times stand on their own. There is no measured speed ratio against a loop we never ran.

The optional cross-check takes at most thirteen samples on each axis and sums a table of differences. That tests the arithmetic using a second identity. We also compared the original functions on small inputs and checked that exceptions still reached the caller. For a new application, try a manageable size and inspect the selected method before asking for an enormous result. See the [derivation](DERIVATION.md) and the [full results](RESULTS.md).
