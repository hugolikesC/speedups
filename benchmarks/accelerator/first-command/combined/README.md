# Six kinds of work in one process

[Download Packet 1.1.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.1.0) · [Examples](RELEASE.md) · [Launch measurements](RESULTS.md) · [Short report](SUMMARY.md) · [Plan](PLAN.md) · [Source](../cmd/combined)

The [original packet](../packets/README.md) handled queries on tables, totals over ranges, repeating updates and weighted walks. This experiment adds [conditional rates](../fast-curve/README.md) and [rounded charges](../../rounded/README.md). Each synthetic application uses the original four requests and adds two new ones. For example, the ferry planner also calculates overflow parking and baggage transfer.

The [added generators](extra) provide a direct loop for each new operation. The [tailored solutions](specialists) know the application and can use shortcuts. They receive the same data as the general methods. The [checks](checks) include large-input identities and comparisons on small inputs. In the mixed checks, all six command types are compared with independent Python calculations in their original order.

From here in a trusted checkout, use Python 3.10 or newer.

```sh
python3 -IBS -bb applications.py
python3 -IBS -bb applications.py --mixed
```

The first run checks 1,920 added requests. The second checks 192 packets of 1, 6, 32 and 128 requests. The length of the two new calculations ranges from one to 127 in small examples, and among 200,000, 10⁹ and 10¹⁵ in large examples. The original four use their previous generators. This is a test of semantic agreement before any timing.

## Reproduce the command study

The [outer reader](split/RESULTS.md) uses the compact path selected on development packets and a standard JSON decoder for other spellings. Its in-memory ratio does not determine the process time. Run `python3 -IBS -bb audit.py verify` to check the saved observations without building any executables.

For new timings, set the variables below to paths for the released [Packet 1.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.0.0), [Packet 1.1](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.1.0) and [Curve 1.1](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.1.0) executables. The controller checks the exact binary identities against the recordings. The fourth executable uses the standard field reader from commit `6083eeba82c184b26356aedfe52aaa907360adf6`. Use the [release build flags](RELEASE.md) in a checkout of that revision with Go 1.27.5 on Apple Silicon. Use the standard build of each interpreter with the portable [Speedups 0.29.0](https://github.com/hugolikesC/speedups/releases/tag/v0.29.0) wheel installed, one for Python 3.13 and one for 3.15.

```sh
work=$(mktemp -d)
for turn in 1 2; do
    if [ "$turn" = 1 ]; then py="$PY313"; else py="$PY315"; fi
    "$py" -IBS -bb measure.py --turn "$turn" --standard "$STANDARD" \
        --original "$PACKET10" --together "$PACKET11" --curve "$CURVE11" \
        --python "$py" --dest "$work/launch-$turn.jsonl"
done
```

Add `--smoke` to run one example per group first. Use a new output file for each run. Full measurement starts 6,336 child processes across the two passes. To rebuild the downloadable archive from the measured executable, run `python3 -IBS -bb package.py "$PACKET11" "$work/release" /path/to/Go-LICENSE` with the matching Go license file.
