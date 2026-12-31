# Reading a value after a swap

Every expression on a parallel assignment reads the same snapshot.
The next line sees the completed exchange. In one example the original
pair is restored after recording its difference. Removing both swaps would
reverse the sign of that contribution.

Other cases rotate three fields, carry offsets through a swap and use
an old value twice on the same line. Large opposing terms cancel before
the assignment ends. The widest block reverses ten fields and combines
their updated values on line twelve.

Run `python3 -IBS -bb check.py`. A restricted arithmetic tree walker checks
each assignment at zero and every unit vector. These determine the offset
and all coefficient columns. It also checks 32 signed inputs per block.
Each example catches both sequential writes within a swap and stale reads
from the start of the block.
