# A faster first frame still has to pay for loading

The first native integer method beat the direct calculation on 164 of 198 ordinary first frames on each Python version. Yet none of those frames could cover the cost of loading the tested binary on its own. Both observations matter. A service with a running engine can benefit on the very first job it receives. A short script may spend longer preparing the engine than it would have spent finishing the work.

## One call for the entire request

The [integer API](../../../docs/first-integers.md) takes the starting field values and an ordered sequence of frames. Each frame supplies replacements and a tuple of items. A score can depend on fields, a second function transforms the score, and an optional ranking returns the highest positions with ties in input order. One native call can run this sequence without creating a continuing program in Python or converting each frame's replacement pairs to a dictionary.

The method tracks which fields the computation read. It can share a reply when the inputs match and none of its dependencies changed. Small bounded tables retain scores and transformations for that invocation. A lookup still checks the actual key. Two fields sharing a bit can cause unnecessary recomputation, and a collision can evict a useful entry. These compromises limit storage while preserving the required answer. The tables disappear when the job ends.

## First observations with the engine ready

The [plan](PLAN.md) fixed 99 applications, two seeds and both ordinary and adverse inputs. One run used just the opening frame. A separate run used the entire history, including that same frame. We gave each method five calls per case in a balanced order and kept the first one. Each call had to pay for its own job setup. A separate evaluator checked the entire reply after the clock stopped. A first observation can benefit from shared machine state even when the method has never seen this application before.

On ordinary frames the sums on CPython 3.13.18 were 19.81 ms for direct Python and 14.53 ms for native execution. On 3.15.3 the corresponding figures were 19.19 and 14.12 ms. The two ratios were about 1.36×. On adverse frames they fell to 1.09× and 1.12×. The candidate won 124 and 136 of those 198 comparisons. Handwritten specialists still completed the ordinary frames in just 10.90 and 10.69 ms in total.

Against constructing a fresh native program from version 0.19.0, the new method won 195 and 196 ordinary frame comparisons. Both sides had already loaded their respective extensions. On complete ordinary jobs, direct Python took 2.82 and 2.87 times as long as the new method. The corresponding ratios on adverse histories were 1.17 and 1.20. These workloads overlap the first-frame cases. Combining them as independent jobs would double count some work.

## A separate experiment in startup

The [cost table](RESULTS.md) also records a local build of the new extension at 278 and 264 ms and loading and configuring it from a file at 32 and 29 ms. Each is a single observation on one shared arm64 Mac. Charging the measured load once across all ordinary frames brought the ratios against direct below 0.45 on both builds. Even the whole set of first frames saved too little compute time to absorb that charge. The 198 ordinary full jobs together could cover both a build and a load, but no individual job did.

Those projections use the file loader and package revision named in that plan. The [optional installed wheel](../../../docs/first-install.md) puts the binary inside the package and avoids a local compiler. Its loader takes a different path. To judge that option, start a new interpreter for every observation and stop only when the application has its first complete answer. Include installation as well if your deployment has to repeat it for every request. The [replay guide](README.md) explains how to check the trial order and every output without depending on a new timing result.
