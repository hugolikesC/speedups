# Which work remains after packing the dot products?

The strongest comparison is the submitted packed integer product, including its scalar path for sparse requests. That method already shares multiplication across shifts. This alternative keeps the squared-error calculation packed through the last subtraction. Both methods build their operands on each call.

For a grayscale patch, put each sample at its image-stride position and reverse the kernel. One integer product gives the dot products. A second stream contains squared image pixels. Adding shifted copies by doubling first across columns and then across rows gives every window norm in logarithmically many large-integer steps. Add the patch norm to **every** field and subtract twice the dot product before decoding.

This works even at discarded offsets. Extend the flattened image with zeros. Each resulting coefficient then sums one squared difference per patch pixel, including pixels that meet a zero. Every coefficient lies between zero and `65025 * area`. Intermediate carries cancel in the exact integer expression. The 72-pixel patch needs 24 bits per coefficient, compared with the submitted 32. Only 144 valid scores are unpacked from the 528-field product. These are work and storage counts. They do not establish a time gain.

For dense tariffs, write the inputs as `a + c` and `b + d` with small unsigned residuals. Correct each packed dot by `c * sum(b) + d * sum(price_window)`. Only a nonzero second offset needs window sums. Clustered requests can trim the price series. Journey histograms use the total pair count as a safe field bound and can remove a large fixed delay before packing.

The best transfer is to dense translated scores with a fixed template, such as squared mismatch along a sensor trace. Sparse demand is the clearest failure case. Twenty weekly starts require just 1,920 scalar terms. Packing unused shifts can dominate, so this path takes direct dots with `math.sumprod` where available. Wide values, sparse durations, temporary buffers and the cost of three-byte unpacking can also erase any advantage. The dispatch thresholds are heuristics.

Run `python3 -B check.py path/to/trial.py` with the reviewed module to compare all ordered integer tuples, including repeated requests and retained answers.
