# Is reusing JSON fragments a general shortcut for fixed labels?

A fixed-label writer takes a tuple of names at construction. For each complete tuple of scalar values it must return the exact compact ASCII JSON array of name and value pairs, sorted by raw label, with a final LF. Values are ordinary immutable Python strings, integers with magnitude at most 10¹⁸ or None. No graph, edits or version IDs are provided. This is deliberately narrower than arbitrary JSON.

## New comparison

Eleven independent authors, I to S, each supply two scenarios and their own specialized writer. Their writer can exploit the type and layout of each application. It can precompute a format or reuse earlier answers. Authors know the protocol but have no access to the general writers. General writers have no access to these scenarios during development. Freeze their source digests publicly before viewing any scenarios. Keep the same methods on all 44 streams from seeds 392699 and 665953. Cases within a family share an author. Two interpreters repeat the same problem instances.

Compare eight methods. Use the specialized writer, the full Whole writer from the original study, its Unchanged variant, the checked and trusted interfaces of the [installed design](../../../docs/fixed.md), the two corresponding interfaces of a new Python template writer, and a checked CPython extension. The main comparison is the checked extension against the fastest of the specialized, Whole and Unchanged methods for each stream. That comparison can pick its best method in hindsight. Also report the pure Python alternatives on the same data. Test adversarial inputs including invalid calls outside the clock. Reject success claims for methods that return a wrong answer.

For each stream run one excluded warm pass then eight rounds using the [position and neighbor balanced schedule](../../sequence_trials.py) with PYTHONHASHSEED=280173. Measure with perf_counter_ns. Include a new writer, preparation of labels, each complete answer and release of the writer. Keep the replies until after the clock and compare every byte with independent full serialization. Record the first response and the complete stream. Exclude data generation, compilation, module loading and verification. Record extension build and load costs separately. Keep raw clocks. Sum per-stream medians and report wins and losses under CPython 3.13 and 3.15. Separate first replies from entire streams. Always interpret the extension as a local optional build with measured startup costs.

## Familiar and transferred data

Revisit the 22 known applications separately, with hand-written calculations and the two graph paths. Also compare the writers on [eight dashboard views](../package/real/README.md) derived from measured file histories. Use Whole as a repeated control for the missing specialist in those views. These supplementary workloads do not affect the primary comparison. The dashboard timings describe preparing replies from available values. They exclude Git and analysis.

For the complete application follow-up use Fast and Whole from the
[matched comparison](../matched/PLAN.md), the checked and trusted FixedRows
interfaces, the checked template and the checked extension, all with the
hand-written calculator. Also test the packaged EditGraph calculator with
the checked FixedRows and extension writers. Predeclare the programs and
supply edits before timing. Compare both the specialized calculator and
the graph with the same writers. Keep this follow-up separate from the
new writer-only results.
