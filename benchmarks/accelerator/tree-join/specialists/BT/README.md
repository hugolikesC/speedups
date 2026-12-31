# Replay statistics by arena

This solver uses the fixed five tables, join columns and arena label of the replay application. A dictionary keyed by phase ID shares one accumulator between CPU and GPU observations. Each side records its count and signed sum. Multiplying counts gives the number of processor pairs. Distributivity gives their weighted total by multiplying the two sums.

Each phase row transfers those results to its session, applying the phase weight only to the total. Pacing windows share the session dictionary. Each session row combines its phase and pacing results and contributes to its arena. Positive counts preserve groups even when weights cancel.

The two parent tables each need two passes. Duplicate IDs share storage while every physical parent row contributes separately. Sparse signed IDs and arbitrary order work without an array indexed by ID. Different schemas require different loops.
