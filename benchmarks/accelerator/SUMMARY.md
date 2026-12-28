# What a shared accelerator saved across 99 applications

A batch of requests comes back after a small change. Must the application do the whole calculation again? The first shared release brings four opportunities for reuse into one program. It shares identical requests, remembers the fields actually read by each calculation, shares later transformations when the intermediate values agree and can maintain the winning positions. If the requests and relevant fields stay unchanged, it can return the previous immutable reply. A fresh path remains available when little work repeats.

## What we compared

The study used 99 independently written synthetic applications in three equal groups. The first maps a score and a transformation over every item. The second lets a score read fields that change between requests. A score can read one field to choose which field to read next. The third also returns a fixed number of leading positions. Higher scores win, with the earlier position breaking a tie. Two appearances of the same item can both win. Each application includes ordinary traffic and an adverse stream chosen to make reuse harder.

Before opening the workloads we published a [source lock](sources.json) for the runtime, comparison code, plan and 99 submissions. All 99 passed admission. Two held seeds and both kinds of traffic ran on CPython 3.13.18 and 3.15.3 on a shared arm64 Mac. Each job compared five complete solutions. Direct evaluated every position. Frame shared identical items within one request. Across used an unbounded cache for a single job with field notifications. Special was the application's own optimized solution. Integrated used the same portable entry point with capacity 4,096 and automatic selection throughout.

Each measurement began before setup and covered every request, change, callback, ranking and reply. A direct oracle checked all output values and positions. The [plan](PLAN.md) balanced ten scored calls per method after warmup. In total that gives 39,600 scored calls. We also ran each measurement file through a separate replay that checked answers and work counts. Replay checks the recorded experiment, without recreating elapsed times.

## The gains and the cost

Against Direct, the shared program won all four ordinary comparisons for 52 applications. Of those, 39 also stayed within twice the direct time on every adverse comparison. Fifteen met both conditions and reached a geometric mean of at least 2× across the ordinary seeds on each build. Four won every ordinary and adverse comparison. The counts overlap. In the photo caption pagination example, the weaker of the two ordinary geometric means was 5.15×. Its worst adverse comparison was 0.70×, a slowdown.

Across all ordinary jobs the ratio of total direct time to integrated time was 1.136× on 3.13 and 1.090× on 3.15. The sums of medians tell a different story under turnover. Those ratios fell to 0.684× and 0.672×. A program running the same code on both types of traffic needs to account for those losses.

Across the ordinary inputs on one build the direct path called the score function 1,066,920 times and called the transformation equally often. Integrated reduced these counts to 270,119 and 174,168. That eliminates about 79% of the calls. Each saved call still leaves work such as checking keys, recording reads, maintaining tables and gathering ordered results. Cheap functions can cost less than that machinery.

## Which comparison matters

Against the fastest of Direct, Frame and Across on each job, no application won consistently on ordinary traffic. Adding Special made the gap wider. An application that knows every possible input may build a compact lookup table and gather answers in one operation. A library receiving opaque Python functions cannot infer that representation safely. The [full results](RESULTS.md) include every loss. The next useful target is the cost of finding and maintaining reusable results when the calculation itself is small.
