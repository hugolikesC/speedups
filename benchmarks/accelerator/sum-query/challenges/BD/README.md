# Repeated keys across joins

Each total includes every complete row selection, even when rows share all four values. In `relay`, one key yields sixteen paths. In `switch`, rows sharing an incoming key lead to different descendants. The `broken` chain has matches on every edge yet no complete path.

The `cutoffs` and `stair` cases distinguish strict comparisons from ties across successive levels. The latter has nine ordered key sequences and 72 physical paths. In `fanout`, siblings test the same key differently. The `detour` chains share numeric keys but remain independent. In `offset`, summing opposite values before squaring would erase two equal contributions.
