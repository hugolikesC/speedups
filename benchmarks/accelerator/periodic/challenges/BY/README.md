# Alternating projections can keep changing the state

Each individual update gives the same result when applied twice. Every pair changes meaning when reversed. A solver that treats alternating projections as one permanent reset can therefore miss drift, reflections and polynomial growth.

The first two cases preserve different opening coordinates. A cancellation leaves two old copies visible, while a dense pair removes every initial dependency but retains an offset. One transfer takes an extra tick to clear its backup bank. The final example produces signed cubic growth beyond machine integer range. All answers include the exact final phase, even when the last pair is incomplete.
