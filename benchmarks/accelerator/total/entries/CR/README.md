# Detecting late repetition in two stages

Each stage samples both halves using two different even strides on opposite parities. This reduces the risk of sampling only the unique headers in a regular stream. When only one half shows repeats and the samples share no keys, only that half gets a dictionary. Preparing a list of intermediate values lets the second stage detect reuse even among unique records.

For a selected region, verify identical halves before folding them. Evaluate distinct keys and replay answers in order. Constant regions need one result. Short regions skip sampling. A dictionary saving at most one call in sixteen skips replay.

Work and storage are linear under ordinary hashing. Sampling can miss repeats or trigger needless work. Start with 2,048 distinct integers and set the second item in each half equal to its first. With identity preparation, both stages build and discard nearly full dictionaries without saving a single call.
