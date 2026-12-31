# Short routes beside a large migration archive

I found no correctness defect by inspection in `benchmarks/accelerator/fresh-process/native/reach/D/candidate.rs`. I checked the Python example without running Rust.

Self requests succeed. Tarjan explores everything reachable from other requested sources. Within a component every vertex reaches every other. Each edge between components decreases the component ID. This rules out paths toward larger IDs and lets D propagate bits in topological order. Each receiving row has space for all earlier seeds. Parallel edges between components require only one transfer.

Each release page links to a resource index listing its checklist. Navigation also leads to a migration archive. At n = 4,096, condensation reads all 23,539 original edges twice. The 1,024 distinct sources and 1,024 distinct targets tie, so D propagates backward. Depth-first search finishes the checklist sinks in version order. Every archive page reaches only the first and last checklists, bits 0 and 1,023. D transfers all 16 words between and including those endpoints. The archive’s 20,465 internal edges require 327,440 word unions, including 286,510 with zero input.

Try a breadth-first probe capped at four edge inspections per request. Accept witnessed paths and pass unresolved pairs to D. Here each target appears on inspection three, totaling 3,072 inspections. Failed probes add work, and one unresolved source can still expose the entire archive.
