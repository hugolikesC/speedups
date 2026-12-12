# Environmental status and fan vibration

`workload.cases(seed)` returns two synthetic streams. Each snapshot contains a complete name-to-version table and the payloads for exactly those versions. Both streams use integer measurements and a private random generator. Every snapshot owns fresh dictionaries and lists. The version of a returning record refers to its original measurement.

## r-sensor-status

A building dashboard polls 96 indoor probes every 30 seconds, starting at 08:00. Each probe transmits every 15 minutes on a staggered schedule. The board shows the latest accepted reading, with temperature in tenths of a degree Celsius, relative humidity, battery voltage and radio signal strength. The sample minute is measured from midnight. A version combines that minute with the probe number.

From 08:04:30 until 08:06:30, a restarting gateway replaces twelve readings with one shared link-down record, version zero. On recovery all twelve previous versions return. A missed packet is never replayed. The next scheduled transmission updates its reading. Across 32 snapshots, 14 produce exactly the same bytes as their predecessor.

## r-fan-vibration

Sixteen fans each have four three-axis probes. Each 100 ms packet summarizes 200 samples per axis at 2 kHz. A synthetic 100 Hz vibration varies with fan load and probe gain, with independent integer noise. Each axis reports the floored root mean square and absolute peak in thousandths of standard gravity. Temperature changes more slowly. The version combines the acquisition window with the probe number.

The gateway arrival order varies. One missed heartbeat holds four records. Two missed heartbeats hide the unit, and its first heartbeat back restores the previous records until a fresh window arrives. The 24 snapshots contain 60 or 64 names each. Every snapshot changes.

## Check

Run `python3 -B check.py` in this directory with Python 3.10 or later. The check uses seeds 1 and 2. It validates packet timing, exact JSON types and bytes for returning versions, container independence, deterministic replay and the complete output size including line feeds.

Generation and signal processing are input preparation. These are illustrative traffic patterns, with no measured hardware or network data.
