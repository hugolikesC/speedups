# Studio fixture labels to lighting console names

A studio exports fixture labels such as `Front Spot 00000001`. The lighting console expects `FRONT_SPOT_00000001`. Uppercase the letters and replace each space with one underscore. Keep all digits, including leading zeros. Each input position needs its own result, even when a fixture appears in multiple cues.

The synthetic inventory uses four zones, eight fixture types and an eight-digit serial. The seed selects the starting zone, type and serial. The serial increases at each position and stays below 100 million even at the largest allowed seed and batch size. This makes every generated batch distinct within itself. Conversion accepts arbitrary order, repetitions and labels drawn from different batches.

## One batch

The scalar conversion uses two string methods. The batch implementation joins printable ASCII labels with line feeds, runs both methods on the combined string and splits at the line feeds. No valid label contains a line feed. Neither operation changes that separator or introduces a new one. Each label therefore receives exactly the scalar transformation. The empty input is handled separately.

A uniform batch needs just one conversion. For batches of at least 64 positions, at most eight distinct labels in the first 16 positions trigger grouping. A temporary dictionary keeps distinct labels in insertion order. Their converted names are looked up in the original order. The sample only affects the choice of algorithm.

Joining and splitting require temporary storage proportional to the text processed. Short batches can favor the scalar loop. A repetitive prefix followed by mostly distinct labels can make indexing wasted work, and a diverse prefix can hide later repetition. Inputs containing line feeds would require a different separator or independent conversion.

Run `python3 -B -bb check.py` to check both seeds through 8,192 labels against scalar conversion and an independent character translation. The checks also cover permutations, mixed batches, duplicate labels and empty input.
