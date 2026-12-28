# Local-link resolution on static trees

[The design](PLAN.md) specifies the two clock boundaries and inputs. Use a matching source revision on a POSIX filesystem with Python 3.10 or later. Running or replaying full inputs requires local Git access to the three published commits in the design. A shallow clone may omit them. The scripts use only local ls-tree and archive operations, with protocols and lazy fetching disabled. They do not check out a revision or execute archived source. Use a trusted repository. Only ordinary UTF-8 file names are supported in these fixed fixtures.

Run from this directory. The default input repository is the containing checkout. Supply --repo DIR to trial.py for a separate local clone of that history. The code under test still comes from the checkout containing trial.py.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb check.py --index
python3 -I -B -S trial.py --check
~~~

The standalone test checks normal resolution, exact-query memoization and prefix caching. Add --index to include the installed source tree's PathIndex. All aliases and traversal probes stay inside a temporary test area containing a project and a sibling with a similar name. Cases cover links out of the project and back, relative and absolute symlinks, missing leaves followed by parent steps, Unicode and case aliases, loops, and changes in request order. A loop can yield an exception or a Boolean according to the interpreter. Compare the same outcome type to the reference. The smoke test uses artificial clock ticks and synthetic data, with Normal standing in for the fourth method when --index is omitted. The full --check additionally compares each method's complete ordered answers on the six fixtures in both stages without timing.

To inspect archived records offline or to repeat their correctness checks with local Git objects available, use

~~~sh
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S trial.py --replay py313.json py315.json
python3 -I -B -S tables.py
~~~

Verification checks the recorded source hashes, enrolled metadata, timing orders, positive integer durations and canonical JSON body digest. Replay also reconstructs the inputs and checks all methods against fresh reference answers. It does not remeasure elapsed times. The hashes detect accidental changes. They do not prove when or where the original measurements were collected.

To collect fresh data, use new filenames. Run the two commands sequentially.

~~~sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out new313.json
python3.15 -B -S trial.py --measure --out new315.json
python3.13 -I -B -S trial.py --verify new313.json new315.json
python3.13 -I -B -S tables.py new313.json new315.json
~~~

Every timing row contains method and nanoseconds for the complete stage. Rounded ratios above one favor the index. A faster inventory pass can have a smaller effect once reading and parsing are included. This is an in-process comparison on static inputs. It cannot establish a filesystem security boundary or protect a check against concurrent changes.
