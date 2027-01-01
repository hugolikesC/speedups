# Six kinds of work in one process

The [original packet](../packets/README.md) handled queries on tables, totals over ranges, repeating updates and weighted walks. This experiment adds [conditional rates](../fast-curve/README.md) and [rounded charges](../../rounded/README.md). Each synthetic application uses the original four requests and adds two new ones. For example, the ferry planner also calculates overflow parking and baggage transfer.

The [added generators](extra) provide a direct loop for each new operation. The [tailored solutions](specialists) know the application and can use shortcuts. They receive the same data as the general methods. The [checks](checks) include large-input identities and comparisons on small inputs. In the mixed checks, all six command types are compared with independent Python calculations in their original order.

From here in a trusted checkout, use Python 3.10 or newer.

```sh
python3 -IBS -bb applications.py
python3 -IBS -bb applications.py --mixed
```

The first run checks 1,920 added requests. The second checks 192 packets of 1, 6, 32 and 128 requests. The length of the two new calculations ranges from one to 127 in small examples, and among 200,000, 10⁹ and 10¹⁵ in large examples. The original four use their previous generators. This is a test of semantic agreement before any timing.
