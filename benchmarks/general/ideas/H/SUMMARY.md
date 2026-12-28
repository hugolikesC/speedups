# Filtering packed columns with a shared list of row ranges

Consider an inventory export with three columns. Each product has an eight-byte code, a four-byte quantity and a twelve-byte bin label. A filter keeps 4,096 of 8,192 products in eight runs of 512. A loop that slices each selected field creates 12,288 pieces before joining them. The same selection fits in eight pairs of row numbers.

The first run starts at row 96 and stops just before row 608, counting from zero. Multiplying both endpoints by eight gives byte offsets 768 and 4,864 in the codes. Multiplying by four gives 384 and 2,432 in the quantities. Widths can vary between columns as long as every field within a column has the same width. The export keeps the columns aligned without decoding any values.

## Building and using the ranges

The filter in `experiment.py` accepts a mask with one byte per row and at least one packed column. All inputs are immutable byte strings. A flag of one keeps the row and zero drops it. Each column must hold a positive whole number of bytes per row. An empty mask requires empty columns. The result is a tuple of packed byte strings in input column order.

Validation counts the ones and checks that every other flag is zero. The planner finds a one and searches for the next zero. If only 20 ones remain, a run can span at most 20 rows. If those rows are all ones, the search can end without examining the trailing zeros. Resuming after each gap produces disjoint ranges that cover every selected row exactly once in order.

For multiple runs averaging at least 256 bytes in a column, the planner takes a memory view of the column and a subview for each range. Joining the views writes the final bytes without first copying each piece. Shorter runs use ordinary slices or direct filtering for one-byte fields. A single run takes one slice per column. Keeping every row lets the result reuse the inputs.

There is no warm-up or cache maintenance. Each call pays for validation and builds any ranges it needs. The planner discards the ranges when the output is ready. Processing columns in turn limits live views to one column at a time. Packing objects or computing a mask solely for this operation can outweigh the savings. Callers that already know the ranges can skip discovery.

## What the counts show

The demonstration also extracts four sections of a two-channel recording and crops a 320 by 96 RGB image to its central 224 columns. Across these three synthetic calls, all methods returned the same 199,680 bytes. Slicing by field created 43,008 pieces. Slicing by run created 124 pieces. Both wrote 199,680 temporary payload bytes and read them again during the joins.

Both view methods avoided those temporary copies. One view per selected field required 43,013 view descriptors including the parent views. Grouping required 129 descriptors and 108 range pairs. All methods checked 110,592 mask positions. After validation, filtering each column examined 71,680 positions and the shared searches covered 53,696. These are logical counts. They exclude object headers, allocator work and internal buffering.

## Where it breaks down

The planner accepts multiple runs averaging at least eight selected rows. Both cutoffs are heuristics. If early runs are short, the planner may count transitions from zero to one to decide whether to continue. On 8,192 alternating flags, it searched 16 positions and checked another 8,177 before falling back to 4,096 slices. Runs of seven also miss the cutoff, even when grouping would save many slices.

## Beyond filtering

In `trial.py`, several fields share a list of positions that may include repeats. A 256-byte window can serve as a lookup table for a group of positions. A resize reuses pixel positions across scan lines. A race report puts checkpoint readings in finish order. A calendar export selects open weekdays across machine schedules. A warehouse pick list tests the adverse case of requests jumping between distant positions.
