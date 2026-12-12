# How far should an edit travel?

A parcel increases in weight from 101 grams to 199. Its charge still uses the same 100-gram band. The scale reading changed, but nothing downstream of the band needs to run. At 201 grams the band changes and the bill must follow. This [small example](package/README.md) illustrates an opportunity beyond skipping calculations on entirely untouched data. An edit can lose its effect inside a program.

We studied a network of pure calculations. Each operation reads earlier results or input slots. The caller supplies the connections, the required outputs and all input changes. For every edit the engine must produce a complete tuple of answers, even when the changes cancel out. Results can be integers, strings, bytes or None. The program cannot vary with hidden state. If a callback reads the time or an unreported setting, the engine can return a stale answer.

## A fast route through the network

The [selected method](F/README.md) first removes operations that cannot affect any output. It numbers the rest in reverse order. Each set bit in an integer means an operation is ready to be reconsidered. Taking the highest bit first processes all changing parents before their children. A child with three changing parents still runs at most once during that update. A result identical in type and value to its previous result can stop the change there.

Following events individually costs time. When edits repeatedly reach the same calculations, a complete previous traversal can supply a safe order for the next one. On broad edits the engine can switch to a simple pass over the remaining operations. It may give up chances to skip work. It still has to produce every correct answer.

## Results on unseen programs

We [fixed the choice](CHOICE.md) on ten development streams before looking at six further families. With two scenarios and two seeds per family, the test comprises 24 streams and 2,008 complete answers. Each median comes from eight measured rounds after a warm pass. It includes constructing the engine, the initial answer, the edits and releasing the engine. Inputs and the calculation plan are prepared in advance.

On CPython 3.13 the faster full traversal per stream took 165.071 ms summed over all streams. F took 92.489 ms and won 18. On 3.15 the totals were 139.031 and 85.000 ms with 14 wins. B was slightly quicker overall on that second interpreter. The [full tables](RESULTS.md) preserve every loss. Two seeds of a shared program are related observations.

For a [help centre](N/README.md) an editor changed nine of the 48 linked articles. F ran 1,350 callbacks per stream versus 70,080 for the full traversal. One seed ran almost 25 times as fast. In the [solar output calculation](O/README.md), almost all inputs changed on every request. F saved few calls and took over twice as long. Across all 24 streams the simple sweep A made fewer calls than F, 479,656 versus 587,185. It still took 124.702 ms on 3.13. Checking which calls to skip can be expensive.

## Where it fits

Four [directory catalogs](catalog/RESULTS.md) built from public Git histories gave a 4.94-fold reduction in calculation time on 3.13. That saved about 11 ms. Building inputs and the reference answers took much longer. In [complete applications](../pipeline/RESULTS.md) an efficient hand-written calculation sometimes beat even a graph that skipped most callbacks. Compare with the best program you already have.

The [package](../../docs/graph.md) lets a caller declare operations with local handles or supply an indexed plan. Both interfaces reproduced all 2,776 development and test answers. Large dependency indexes have a cost. A [memory check](verification/README.md) shows a sharp drop when a size limit switches the strategy to full passes.

The most promising cases combine frequent edits with independent branches. Count how often an edit reaches everything, then measure the full stream with your actual functions and the same output contract.
