# Archiving equipment status traces

These workloads use the **pack** operation from target AI. Each input is a pair of the operation tag and a tuple of independent byte strings. A sample is 0 or 1. The output is a tuple of complete encodings in the same order. Each pair of bytes records a positive run length and its sample value. Runs longer than 255 samples split into consecutive pairs. For instance, 260 minutes off followed by two minutes on gives the pairs (255, 0), (5, 0), (2, 1).

The streams describe separate machines or sensors. They share an alphabet and a sampling convention within each job. There is no common source image or shared edit history.

- **Ordinary** records six conveyors for one day at one sample per minute. Each starts between 06:00 and 07:30 and works one or two eight-hour shifts. Production batches last 45–135 minutes, interrupted by 6–22 minute changeovers. The shift boundary truncates the final batch or gap.
- **Adverse** records six parcel sorter beams for fifteen minutes at one sample per second. A parcel covers the beam for 1–3 seconds and leaves a gap of 1–7 seconds. Frequent transitions produce many short runs and leave fewer opportunities to reuse long stretches of samples.

## Specialist

For a binary trace, searching for the opposite value finds the next run boundary. The specialist counts rising edges in the first 64 samples and tries this approach only for streams at least that long with fewer than four such edges. It validates the entire alphabet first by stripping both permitted bytes from the ends and checking that nothing remains. It then searches forward from each boundary and splits long runs at 255.

Short, busy or nonbinary streams use a scalar counter. The decision affects work only. A quiet opening followed by many transitions can cause an extra validation pass and many short searches. All processing is local to the call. Work is linear in total input length plus the number of streams. Validation can temporarily copy up to one stream, and each encoded result can occupy up to twice its input length. Sample intervals and device identities are outside the encoding.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or newer. The checks compare complete ordered answers and exact types against independent grouping, including empty streams, repeated inputs, changing run lengths and nonbinary samples.
