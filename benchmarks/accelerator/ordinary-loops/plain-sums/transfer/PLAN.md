# A broader test of the first call

Before requesting implementations, fix these 24 questions and the comparison. The aim is to find out how often an automatic attempt helps on a mix of work. Four questions deliberately address a large coordinate or a higher power. Some other questions resemble earlier counting methods. Others involve event order, text processing or relationships between values in a list. The mixture is a design choice. No population frequency is implied.

The contributors receive one question each, no candidate implementation, and a common [program brief](BRIEF.md). They can choose any ordinary solution including a direct formula, sorting or a library function. The contributors have worked on earlier comparisons and may anticipate some arithmetic patterns. Treat this as a new set of examples chosen before the implementations, with no claim of independent blind testing. Keep every answer, shortcut or refusal in the totals.

| ID | Question |
| --- | --- |
| D | Find the total buffer space used by n uncompressed square images whose side starts at a large value between 1,000,000 and 3,000,000 pixels and increases by one pixel per image. Use one byte per pixel. |
| G | Find the longest uninterrupted run of valid readings in a sequence of n sensor readings, where a missing reading is represented by a sentinel value. |
| R | Count the periods when two conveyor belts show the same station number. Both displays cycle from zero through a common number of stations, advancing at different integer rates. |
| V | Sum the fees for n reservations at a venue. Each reservation is charged by the number of whole desks it occupies and each desk seats a fixed number of people. Group sizes increase by a fixed amount. |
| AA | Count equal adjacent words in a synthetic text with n space-separated ASCII words. Treat letter case as insignificant. |
| AE | Find the sum of cubed deviations of n consecutive integer ticks from a fixed reference. First tick is at least a billion and the reference is near zero. |
| AM | Calculate the perimeter in metres of all n individual rectangular garden beds. Both dimensions grow by small fixed amounts between beds. |
| AN | Count the number of disjoint merged booking periods from n unsorted integer intervals. Touching endpoints should be treated as one continuous period. |
| AS | Find the largest drop from an earlier reading to a later reading in a stream of n integers, returning zero if it never falls. |
| AY | Count how many complete one-minute intervals are in the overlap of two periodic maintenance windows over n minutes, with independently chosen periods and durations. |
| BD | Calculate the sum of squared distances of the cells in a rectangular grid of roughly n cells from a fixed point. Both grid coordinates start close to zero. |
| BH | Count the distinct products in n successive synthetic purchase entries whose total quantity across entries reaches a fixed limit. |
| BJ | Calculate the total fixed-width printing cost for n consecutive serial numbers, including leading zeroes and a small fixed fee per label. |
| BO | Compute the total absolute position error for n measured points given as two lists of signed integer coordinates. |
| BP | Count all possible ordered selections of four different players on each of n separate teams. Team sizes increase by one each time, starting at between six and twelve players. |
| BQ | Compute the total number of displayed decimal digits of all the integers from 1 through n. |
| BT | Find the highest number of guests in a room given n timestamped arrival or departure events. Departures at a moment are processed before arrivals at that moment. |
| BU | Total the combined charge for n one-minute time slots, with a fixed basic price per slot and a reduced price during a single known range of minutes. |
| BW | Compute how many balanced top-level groups appear in a synthetic string of roughly n parentheses, ignoring nested groups in the count. |
| BY | Sum the squared thicknesses of n consecutive material layers. The first layer is 2 to 8 units thick, and each layer increases thickness by one unit. |
| CI | Compute a weighted sum of the first n positions visited by following a small deterministic route table, with a price per position. |
| CJ | Compute the sum of products of row and column addresses over a rectangular tile of approximately n elements. Both addresses come from absolute coordinates above ten million. |
| CO | Determine how many transition points are in a synthetic sequence of n batch labels, where a transition occurs when the current label differs from the previous one. |
| CR | Count the number of distinct item pairs in a list of n small nonnegative integers whose values add to a target. Pairs of equal values require two occurrences. Count value pairs, ignoring order. |

## Timing

Compare ordinary Python with 0.39, 0.41 and the new ordering through `Accelerator().run_loop`. The earlier versions separate the combined effect of the small-call and polynomial changes from the additional benefit of changing when a formula is read. For each read keep the input and program identical across methods. Include all 24 questions at size 8 and 100,000 with imports ready, paying for a new engine from construction through the first returned result. At 100,000 also compare fresh processes with empty and prepared bytecode directories. Start before launch. Include imports, reading and decoding input, printing the result and waiting for exit. Exclude installation, preparing the separate bytecode directory on other inputs, generating and encoding the arguments and checking the answers. File pages may be cached.

Use CPython 3.13 and 3.15 on the same Apple Silicon Mac. Take the median of three shuffled blocks per job. Reverse job and method order and change the seed for pass two. Divide sums of job medians. A win requires a ratio strictly above 1.10 before rounding on both passes at the same boundary and size for that interpreter. Report worst individual losses, counts of shortcuts, absolute times and the aggregate. Retain the distinctions between a direct loop, a library call and a solution that already applies a formula. Every implementation gets the same treatment.

Use a separate small checker in every module, including empty cases. Require exact integer answers, unchanged arguments, reproducible generation and matching checks on all Python versions. Do not alter the engine based on these new programs before measuring it.

The [candidate checksums](../candidate.sha256) record the exact engine files chosen before the new questions were distributed. Compare them to the tree containing the implementation and results when those are published.
