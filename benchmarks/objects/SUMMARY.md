# What happens when the input is already a dictionary?

The fixed-label writer has a useful advantage. It knows every field name before the first call. It also competes on an unusual output format, a sorted list of pairs in ASCII with a final newline. Someone who already has a Python dictionary and needs one ordinary JSON object might reasonably ask how much of the advantage survives.

We gave all eight methods the same stream of ordinary dictionaries. Keys can appear, disappear and move. Every call must return a complete compact UTF-8 object in insertion order. A writer cannot see future inputs. It gets no change list or advance layout. The five checked candidates accept plain string keys and values drawn from strings, signed 64-bit integers, booleans and nulls. A general JSON library handles far more inputs.

## Which shortcut won?

The [selection comparison](CHOICE.md) used 12 streams from six development scenarios. Two C variants tried to save parts of the previous document. The simplest C variant traversed the entire dictionary every time. On a display with mostly unchanged measurements, keeping the old layout more than halved the time. On shuffled integer buckets, tracking changes cost more than starting again.

By the sum of complete stream medians the [stateless writer](A/README.md) won. It visits each entry once, checks the exact Python types, scans groups of eight bytes for potential escapes and writes integer digits in pairs. Short Unicode strings can go straight into the output buffer. The writer starts each call with 2 KiB of scratch space and releases any temporary allocation before returning. It holds no references to previous inputs or replies. CPython itself can keep a UTF-8 copy on the original string. The [independent tests](edges/README.md) show an example with 16,385 extra bytes retained on one long string.

## Testing the choice

We published the selection before opening eleven new applications. Two seeds per application produced 22 streams and 3,560 dictionaries. Each pass required 5,129,532 bytes of output. We retained all replies during timing and checked each byte afterward. Every library matched the reference on every stream. One warm pass preceded eight balanced rounds. Extension loading happened before timing.

On [CPython 3.13](RESULTS.md), the configured standard library took 32.609 ms in total. UltraJSON took 21.716 ms. Direct orjson took 3.248 ms. The selected writer took **3.063 ms**. It won 16 of 22 streams against orjson. One subtitle stream took about 50 percent longer. A separate [export](project/README.md) turned our own measurements into 2,138 flat records. That took 0.233 ms against 0.368 ms with orjson. We timed serialization after preparing the records. These are small absolute differences.

## A reason to repeat the experiment

A six percent margin is easy to overinterpret. In [16 fresh processes](repeat/RESULTS.md) we rebuilt dictionaries by reading exactly the same JSON documents. Every worker ran both encoders. Each alternated the order of two paired calls and preserved the complete output. With fresh dictionaries the median ratio favored the chosen method by about four percent. It won all 16 workers. Give each encoder an untimed pass over the same objects first and the median ratio moved to 0.994. The new writer then lost 14 of 16.

When both methods used the same orjson decoder inside the clock, the median advantage on the synthetic applications shrank to half a percent. The project exports showed larger differences, about 39 percent higher throughput on fresh records and eight percent with decoding included. The repetitions used one arm64 Mac. They measure sensitivity to the input preparation and machine state.

The [package guide](../../docs/fastobjects.md) shows how to build the writer once and load it again. Try it for large volumes of flat records. Keep a general encoder for nested values and compare complete job time if the service also parses, computes or writes to disk.
