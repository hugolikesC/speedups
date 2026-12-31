# Applications reserved for confirmation

These are the 24 additional generators listed in the [decision record](../DECISION.md). All 72 source and explanation files match the fingerprints in [the selection commit](https://github.com/hugolikesC/speedups/commit/20fad94a91421657b8eddb94b0d89c175a25bc92). No adjustments were needed after opening the application code. For the other 24 applications we used a new seed on each earlier specification. All applications are synthetic.

| Operation | New applications |
| --- | --- |
| rect | [AS](AS/README.md) · [BJ](BJ/README.md) · [BT](BT/README.md) · [CI](CI/README.md) · [D](D/README.md) · [AA](AA/README.md) |
| text | [AY](AY/README.md) · [BO](BO/README.md) · [BU](BU/README.md) · [CJ](CJ/README.md) · [G](G/README.md) · [AE](AE/README.md) |
| reach | [BD](BD/README.md) · [BP](BP/README.md) · [BW](BW/README.md) · [CO](CO/README.md) · [R](R/README.md) · [AM](AM/README.md) |
| span | [BH](BH/README.md) · [BQ](BQ/README.md) · [BY](BY/README.md) · [CR](CR/README.md) · [V](V/README.md) · [AN](AN/README.md) |

We generated 144 distinct complete inputs across both groups and three sizes. Each input had the same bytes on CPython 3.13 and 3.15. Recompute the checksum of the additional sources from the parent directory with this command.

```sh
python3 -B -S -c 'import confirm; confirm.verify_new()'
```
