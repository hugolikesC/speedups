# The shortcut was in the reply

On a status board, a lot of work can go into saying the same thing twice. A branch has a new balance, one help topic needs translation, a player has scored. The client still expects the entire board. Can one change to an ordinary program make such updates faster without changing a single byte of its response?

## Test the whole sequence

Eleven independently written [applications](PLAN.md) each supplied a hand-written program and a calculation graph for the same task. A graph can stop propagating an edit when a result stays equal. Our primary method used the engine selected in a [separate experiment](../graph-edits/CHOICE.md). It also kept the most recent JSON value for each field. Both choices were fixed before inspecting these applications.

Two seeds per application gave 22 streams. Each method returned 2,374 complete documents totaling 11,822,011 bytes. Every run began with fresh instances and ended after releasing the engine. All replies remained available. We compared their contents against full recomputation. Inputs, program definitions and incoming edits were prepared beforehand. Each median used eight balanced rounds after one excluded warm pass.

On CPython 3.13 the [initial comparison](RESULTS.md) favored the combined method on 18 streams. Summed medians fell from 114.98 to 65.70 ms. On 3.15 they fell from 104.59 to 64.87 ms, again with 18 wins. This looked like a good case for replacing a hand-written calculation with a graph. But the output routines had also changed.

## Give both sides the same writer

The graph with full JSON formatting took 106.18 ms on 3.13. Substituting fragments accounted for about 40.48 ms of the 49.29 ms total gap. Also, eight hand-written programs used the standard encoder with default cycle checks. These rows contain only scalar values, so a fresh list of these pairs cannot contain a cycle. Disabling that [one flag](cycles/README.md) helped all 16 affected streams in a separate run.

We repeated the experiment, [holding the writer fixed](matched/PLAN.md) and checking the raw calculation results as well as the formatted replies. The hand-written calculations alone took 51.27 ms on 3.13 and the graph took 51.51 ms. With fragment reuse, complete replies took 65.82 and 65.48 ms respectively. On 3.15 the hand calculations with fragments took 63.72 ms, compared with 64.77 ms for the graph. Either calculator could win by a large margin on an individual workload.

The consistent change was simpler. Keep the hand-written calculator and replace the generic whole-document writer with the fragment writer. It won all 22 streams on both interpreters. The overall gains were 1.61 and 1.51 times. The first reply took longer in every case on both interpreters. Repeated use matters.

## A writer you can use directly

The [public interface](../../docs/fixed.md) takes a fixed tuple of distinct labels and a full tuple of scalar values per call. Prepare the escaped labels and the destination of each value once. Reuse the last document on equality. Otherwise encode only changed values, then join all the pieces. No version IDs or input notifications are needed by the writer itself.

Against the fastest of three direct alternatives per stream, the [checked package](package/RESULTS.md) won 20 of 22 on both interpreters. The total on 3.13 fell from 102.82 to 74.45 ms. The two losses came from a motion report with a specialized integer formatter. The package also offers a path for prevalidated tuples. It took 64.34 ms on the same run. Only use it if the producer guarantees every type and integer bound.

The figures apply to generated application streams on a single host and two interpreters. Few services consist entirely of an update and serialization. Time the network and input preparation as well before predicting an overall change. A [separate trial](accelerated/PLAN.md) compares against formatters that know the field types and can take advantage of the actual application schema.
