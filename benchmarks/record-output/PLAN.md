# Can one encoder speed up complete snapshots across applications?

This is the design recorded before inspecting any generated workloads. The applications are simulated. A test stream consists of consecutive full snapshots from one application. The caller already knows stable version IDs. Each answer must be one complete JSON document followed by a newline. No future snapshot is visible to the encoder.

## Contract

A table maps Unicode names to nonnegative integer IDs. Values map IDs to ordinary JSON data consisting of strings, null, booleans, integers of magnitude at most 10¹⁸, arrays and objects with string keys. The containers are plain Python lists and dicts. Depth is at most 32. Surrogates and empty names are allowed. A version ID always denotes the same serialized payload within a stream, including object member order. IDs can disappear and return, several names can use the same ID, and two different IDs can denote equal payloads. Neither the table nor its values may be modified by an encoder. The producer can recycle Python containers between calls.

Each factory creates an independent encoder. After a call it can retain information from the **current** snapshot and bounded bookkeeping. The caller may retain every returned byte string. The required output is exactly

~~~python
rows = [[k, values[table[k]]] for k in sorted(table)]
reply = (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n").encode("ascii")
~~~

## Selection before testing

1. Freeze six candidate implementations A through F and the two direct implementations before opening the development workloads. A is a simple current-row cache. Direct rebuilds all rows with the expression above. Bound reuses a JSON encoder and sorts name and ID pairs. Independently check edge cases and the version contract. Record and repair any failing implementation before selection, with the failing case kept. A failure discovered in final testing invalidates the claim for that implementation. Keep the failure visible.
2. Use the two streams from each of I through M with seed 650287 for development. Choose the candidate with the lowest sum of stream medians on CPython 3.13. Break exact ties alphabetically. Publish the choice before inspecting test generators N through S. Roles and broad application themes are known in advance. The generators are written separately from the encoders.
3. Test the frozen choice on the two streams from each of N through S with seeds 710239 and 412937. These give 24 test streams across six application families. No retuning. Publish every stream. Repeat on CPython 3.10 and 3.15 as secondary checks using the same choice. Two seeds and several interpreters do not turn six application families into independent populations.

## Clocks and claims

Use an untimed pass, then 16 timed rounds per stream. Alternate positions with the eight cyclic shifts of the index order 0, 1, 7, 2, 6, 3, 5, 4 twice. Each method leads twice. Shuffle the order of the shifts within each block deterministically. Use PYTHONHASHSEED=280173. Time with perf_counter_ns from fresh factory through every call, retaining the complete list of replies and dropping the encoder. Compare all replies to the reference outside the timer. Guard the inputs against mutation. Exclude imports, data generation, validation, discovery of version IDs, disk and network traffic. Include the first response. Record every duration, order, output size, input and output fingerprints, and source digests.

The primary result on CPython 3.13 is the sum of the faster direct median for each test stream divided by the sum of the selected candidate's medians. Also compare with A, the best single candidate in hindsight and the best per stream. Report losses and the count of faster streams. A ratio below 1 means a slowdown. A fast result here says nothing about an application that must first scan every payload to discover changes. Measure that cost separately before recommending such use.
