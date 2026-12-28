# Periodic byte streams under stateful processing

The reusable result is narrow. Replaying an exact cycle works across
deterministic stream processors when the complete entering state is known,
totals add and ordered fragments concatenate. Its biggest risk is that the
input repeats much sooner than the state. For 192 copies of tone 1, the
screening residual advances modulo 255. No state recurs within that band.
The submitted cycle search still processes all 192 pixels plus discovery.

The competitor uses a repeated anchor and the last occurrence of the proposed
word to suggest a prefix. It verifies the full prefix byte for byte. Each
accepted prefix consumes at least one eighth of the remainder, bounding
total verification and tail copying by a geometric series. A later unrelated
occurrence can spoil the proposal and cause a direct fallback.

Three application properties strengthen the comparison.

* Frames retain offsets and states at word boundaries. The final partial
  cycle is a slice of existing output. Conservation of message bytes gives
  the waste without replaying the tail.
* Export alternates at most two comma masks. With odd quote parity, each
  comma is converted exactly once across a pair of words.
* Screening has word period `255 // gcd(sum(word), 255)`. For flat bands,
  striding through a repeated residual ramp and applying a byte translation
  produces pixels even before the state repeats. Constructing the 65,025-byte
  ramp per job and copying bounded block suffixes can outweigh that benefit.

These specializations require more knowledge than a generic state callback.
The checks compare complete ordered bytes, totals, states and exact types.
Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
