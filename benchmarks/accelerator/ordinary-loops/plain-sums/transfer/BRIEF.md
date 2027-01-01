# Programming brief

Write one ordinary readable Python 3.10 module called `workload.py` for the assigned question. Use synthetic examples and only the Python standard library. Imports may come from `math`, `random`, `collections`, `itertools` and `bisect`. Keep the top level to definitions, imports, documentation and simple constants.

Use the approach you would normally recommend to a programmer. A direct formula, a standard library function, a comprehension or a loop can all be appropriate. Avoid tailoring the implementation to any tool or slowing it down deliberately. Explain the assumptions and the units in the module.

- `generate(seed, n)` returns a tuple of positional arguments. Use `random.Random(seed)` for reproducible input. Support sizes 0, 1, 8, 347, 1,000, 2,000 and 100,000. Inside the tuple use lists, simple ASCII strings or plain integers that survive a JSON round trip. Keep the compact encoding below four MiB. Generate the ordinary input, leaving the answer to the function.
- `total` accepts those arguments and returns a plain integer. Preserve the input. Use an efficient solution suitable for 100,000 items.
- `check` takes the same arguments and independently computes the result up to size 1,000. A slower algorithm is fine. Each implementation must work independently of the other.

Compare the small answers for multiple seeds, including empty inputs. Try the large implementation on one full input. Leave timing to a shared harness.
