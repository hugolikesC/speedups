# Finding repeats across different periods

Batches below 32 items use nested maps directly. Larger batches check
the raw keys and then the prepared keys. A uniform batch needs one
answer.

Each check samples a prefix of length `s` near the square root of the
batch size, plus every `s`th position backwards from the end. Every
possible lag occurs between two sampled positions, so an exactly
periodic sequence exposes a repeat.

Distinct samples skip grouping. Otherwise a dictionary maps distinct
keys to answers and restores input order. Dense repeats get a smaller
initial dictionary. Missing keys are evaluated together on demand.
This can save expensive final work even when raw keys are unique.

Sampling can miss irregular repeats. In the 4,096-item negative case,
all 127 sampled positions differ and every other position shares one
value. All 4,096 final calls still run, with extra sampling and storage
for prepared values.
