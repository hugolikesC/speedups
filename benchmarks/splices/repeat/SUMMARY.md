# How stable is the gain from reusing edited text?

One run of an editor comparison made local updates look much faster than scanning whole files. The absolute times also varied considerably between measurements on the same computer. That matters when an improvement is modest or when a few very expensive streams determine the total. We repeated the comparison with the selected editor fixed and new processes, keeping the actual inputs unchanged.

The editor receives a starting byte string and successive replacements at known offsets. It must return a complete answer after each operation, including edits that change length. A client supplies a scan that produces a summary of any piece and a rule for joining neighboring summaries in order. That rule must give the same answer as scanning the combined bytes. The editor can then reuse pieces that survive a change. The producer of the edit has already done the work of locating the difference.

The original selection was H. We kept it even though the benchmark now had fewer competing methods. Whole scans each version afresh. Blocks keeps summaries for fixed blocks. Control is the application-specific implementation, free to exploit the particular quantity being computed. Each approach has to construct its state, answer the entire stream and release the engine while the replies remain available. Setup through the first reply also has its own measurement.

For example, a cached result for an unchanged block can survive a short insertion near the end. A replacement that covers the whole document removes that opportunity.

A process contains all four methods, so each comparison uses paired results from the same worker. We ran six fresh workers per interpreter. Every stream received a warmup followed by four balanced measured passes. The order of streams varied, and the second worker in each pair ran the reverse order. This limits the influence of position. Other applications were still active on the machine, so these are repeated observations on one shared system.

For each worker, we compared the median time of each control with H on the same stream. We combined those ratios by geometric mean, giving every stream equal weight. Then we took the median of the six worker figures. The report preserves the full range and a separate calculation using the sums of median times. Those summaries can disagree because a long stream contributes more to an elapsed total.

The 22 synthetic streams produced 132 comparisons per interpreter and baseline. Against a full scan H won 129 on each version. The median worker speedup was 7.557× on CPython 3.13, with all six means between 7.504× and 7.636×. On 3.15 the median was 7.205× and the range was 7.038× to 7.374×. Twenty individual streams beat whole scans in every worker on each version.

Against the fixed-block control the median gains were 1.766× and 1.735×. H won 120 of 132 comparisons on 3.13 and 127 on 3.15. The application specialists changed the picture. H beat them four times on 3.13 and never on 3.15. It can save a great deal of scanning without being the cheapest solution to a specific problem.

We kept two recorded file histories separate from those synthetic workloads. Both histories beat full scans in every worker, for median worker ratios of 1.917× and 1.989× on the two versions. Against fixed blocks, one history won in all six workers while the other lost in all six. The combined median ratios of 1.192× and 1.226× conceal that steady split. Both histories lost every comparison against their own specialists.

Repeated runs support a narrow conclusion. With offsets already supplied, the selected editor often saves time versus reprocessing a document on these inputs. The result relative to a block cache depends strongly on which document is being edited. The six processes reuse the exact same histories. They reveal sensitivity to scheduling and order, while leaving open the effects of different users, file formats, computers and applications.
