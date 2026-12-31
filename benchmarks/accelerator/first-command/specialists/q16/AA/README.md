# Sharing beacon routes across sail previews

Every square has one fixed successor and pays a signed reward on departure. A new trace ends when it reaches a known route or repeats a square. In the second case the repeated suffix forms a cycle. A backward pass records each new square's distance and balance to the next visit to a chosen cycle origin. At the origin itself this includes one full lap.

For a voyage reaching the origin, division counts whole laps. Subtracting the destination's balance from a lap gives the final partial reward. Shorter voyages use differences of recorded balances. Consecutive previews from the same square can index the newly traced route directly. Longer searches through previously recorded paths build shortcuts by combining two equal jumps with one edge.

Very short forecasts run directly. Longer batches use at most linear storage in board size plus replies. Changing rewards or arrows during a voyage would invalidate reuse.
