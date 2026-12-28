# Print finishing previews for target W

A bindery planner needs to see where each batch will be after its next few
automatic operations and how much processing time to allow. The panel updates
after every change to the plan. It shows estimated service minutes only.
It omits waiting times, competition for equipment and physical movement
between edits.

## Input and output

Both jobs use the `trip` operation. A station maps to its next station and
the minutes spent at the current one. A batch specifies a starting station
and a maximum number of operations. A missing entry means stop at that
station, whether it is a holding rack or a machine awaiting restart.
Each edit replaces one link or removes it. The output includes the initial
panel and one panel per edit. Every panel lists the final station and total
minutes for every batch in the original order.

For example, a batch spends four minutes at a feeder and six at a binder.
If the next station is closed, its preview ends there at ten minutes.
Adding two minutes at the feeder changes the estimate to twelve. Opening
the closed station can change both the destination and the estimate if
the batch still has operations left.

## Workloads

* **Ordinary** uses eight feeder lines, four binding lines, two inspection
  stations and three packing lines. Four planning rounds revise service
  estimates, redirect a feeder, stop and restart a binder and reconsider
  a packing assignment. There are 44 to 52 batches and 36 individual edits.
* **Adverse** models a shift with only one inspection station available.
  Each of eight planning rounds redirects its output to another packing
  line, pauses that packer for changeover and restores it with a revised
  service estimate. There are 34 to 40 batches and 24 edits. Many walks
  converge on the same changing link.

The stage order creates a directed graph with merging paths. The edit
schedule follows machine changes independently of batch starts. This
differs from sampling general bus connections and often editing the first
stop of a selected journey. Batches may share a start and still have
different operation limits. The two workloads draw limits from three to
seven operations.

## Specialist

The specialist builds a reverse index from each station to the batches
that read it and their visit counts. A missing link also registers a read
so its restoration can extend a walk. A change in minutes alone leaves
all destinations and visit counts intact. Add the difference times the
visit count to each affected estimate. This rule also handles cycles in
bounded walks.

On a change of destination, insertion or removal, the specialist takes
a snapshot of the affected batch indices, removes their previous index
entries and walks those batches again. An unchanged write or an edit
outside every current path can reuse the previous immutable panel.

Setup visits each observed station once per occurrence. The index stores
one entry per distinct batch and station pair. A duration update costs
one adjustment per affected batch. A reroute can require rebuilding
nearly every path. Each refreshed panel also copies one result reference
per batch. With short paths and frequent rerouting, index maintenance
can cost more work than a fresh traversal.

Run `python3 -B check.py path/to/trial.py` with the target file as the
first argument. The check compares all four methods against an independent
walk for seeds 1 and 2 and additional cases covering missing links, cycles,
repeated jobs, equal writes, empty panels and saved results.
