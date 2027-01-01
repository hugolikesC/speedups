# Programs for the range-length trial

Each program defines three module-level functions with plain integer arithmetic. No annotations, defaults, decorators, print statements, tests or code at module scope except the docstring, functions and allowed imports.

1. generate(seed, n) returns a tuple of plain integers, in argument order for the two other functions. Choose at least one small rate, stride or origin with Random(seed). Sizes n include 0, 1, 8, 384, 385, 1_000, 2_000, 200_000, 10**12+17. Keep every argument and absolute endpoint within 10**15. Use a positive step magnitude 1 to 3. For a line, exactly n positions. For a rectangle, rows = isqrt(n) and columns = (n + rows - 1)//rows (zero if n==0). Choose your starting coordinates and positive spans = number of positions times the step magnitude for each axis in generate. Distant means starting near 10**10, near means within 10 of zero. Descending positions may cross zero and become negative. Units can be abstract or signed.

2. total takes positional arguments only. Implement the straightforward loop form of the assigned application. Use either return sum(charge for x in range(...)) with a second for clause for a rectangle, or a zero initial accumulator, one or two for loops with a single += and return. No helpers, guards or other statements in total. Use only small integer literals, parameters and indices with +, -, *, **2 or **3 for the charge. Each range has an explicit starting parameter. For ascending use range(base, base + span) or range(base, span + base, step) or range(base, base + span, step). For descending use range(base, base - span, step) where step is a negative parameter, or literal -1 as step. Never use -step as an expression. The span is a plain positional parameter, no arithmetic inside range except start plus span or start minus span. Keep each axis independent. Use the exact spelling requested when specified.

3. check has exactly the same parameters as total. Derive an independent closed formula using integer arithmetic, explaining the identity in comments if useful. It must handle the largest size without loops or lists. Never call total inside check.

## Questions

* **D** Ascend from a near position using an explicit unit step or omitting the step. Total rolling storage fees equal to a fixed fee plus a rate times the shelf address.
* **G** Ascend from a distant position. Sum squared deviations of station numbers from a small signed target, span before base in the stop.
* **R** Descend from a near start. Total position-weighted pulse values, with each weight the signed cube of the position. Use stride -1.
* **V** Descend from a distant start with negative stride 2 or 3 in magnitude. Sum the flat cost plus a rate times the squared position.
* **AA** Ascend in jumps of two from a near start. Add signed calibration offsets equal to rate times position minus a fixed reference. Use span before base.
* **AE** Descend from a distant start. Add a quadratic area equal to (position + margin) times (position + 2*margin).
* **AM** Ascend from a distant start in steps of 2 or 3. Each synthetic load is position times the next two consecutive integers. Sum the loads.
* **AN** Descend from a near start with a stride of -2. Total signed values of a linear sensor drift plus an offset. Use an ordinary for loop.
* **AS** Ascend by one from a near start. Sum a constant fee plus a quadratic position fee. Use a literal range step of 1.
* **AY** Descend by one from a distant start. Total signed time labels multiplied by a rate. Use a plain accumulator loop.
* **BD** Ascend from a distant start with stride 1. Total the squared widths of tiles where width is position plus an offset. Use a plain accumulator loop.
* **BH** Descend from a near start with negative stride 2 or 3 in magnitude. Sum cubes of the signed distance from a fixed small marker.
* **BJ** Ascend from a near start with stride 2 or 3. Sum the product of (index + 1) and (index + 2).
* **BO** Ascend by one from a distant position. Sum the signed volume of each position cubed times a scale. Use span before base.
* **BP** Descend from a near start by one. Sum a weighted square of each coordinate plus a small rate per stop.
* **BQ** Ascend from a distant start. Sum the product of a position and a linear trend in that position. Use step 3 and an ordinary loop.
* **BT** Rectangle, both origins near and increasing. Sum the product of the two coordinates shifted by positive offsets, using two explicit for loops.
* **BU** Rectangle, first origin distant, second near. First axis ascending, second descending. Add the squares of each row and column address.
* **BW** Rectangle with two distant starts, both descending by one. Total a linear fee in both coordinates plus a small constant.
* **BY** Rectangle with first axis near and descending, second distant and ascending. Sum the squared difference between row and column.
* **CI** Rectangle, both near, strides +2 and +3. Total the product of row and column plus a fixed fee. Put span before base in one stop.
* **CJ** Rectangle with first axis distant and descending, second near and descending. Sum the row address times the square of the column address.
* **CO** Rectangle with both starts distant and ascending. Sum three times the row plus a rate times the column. Use an ordinary nested loop.
* **CR** Rectangle with two near starts. First axis ascending and second descending. Sum row squared plus row times column plus column squared.
