# Point replacements in ordered data

The submitted tree transfers well to fixed positions with small, associative
summaries. Its main risk is paying for generality. A local edit can carry
more information than “this leaf changed,” and a short scan can cost less
than maintaining a path of Python objects.

The challenger exploits three different properties.

* **Schedules.** A run with total work W and finish F from zero acts like
  one job released at F − W with duration W. It finishes at max(t + W, F)
  from time t. Two levels of virtual jobs give three short loops of roughly
  cube-root length per edit. Queues up to 32 jobs use a direct scan.
* **Byte fragments.** Store line widths and the sorted fragment of origin
  of each LF. When both fragments lack LF, binary search locates the one
  line whose width can change. Equal lengths need no width repair. If the
  replacement touches LF, preserve the two outer line pieces and replace
  the interior widths. Many separators can make list shifts or a new
  maximum search expensive.
* **Level readings.** Store the entering peak and greatest fall ending in
  each block. Recompute forward until the outgoing peak agrees. A new high
  at the first position can invalidate every block.

The tree retains a worst-case advantage on long schedules and far-reaching
changes. These alternatives test whether fewer allocations or more specific
invalidation rules matter on short and locally changing inputs. Setup,
no-ops and complete answer tuples are included. No runtime ordering follows
from the algorithms alone.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer.
