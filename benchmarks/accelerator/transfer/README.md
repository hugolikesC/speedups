# Which specialist techniques could a library reuse?

Each of the [99 application teams](../README.md) reviewed its own specialist implementation after the [first comparison](../RESULTS.md). The teams identified one main way it saves work and optionally a second one. The [reviews](patterns.json) record the source evidence, proposed interface, conditions and a small test for each proposal. These are engineering judgments about this synthetic suite. They do not establish how much time any technique saved.

## What the caller would need to supply

* **Opaque** means the existing callbacks, parameters and online stream may suffice for the proposed idea (21 cases).
* **Declared** means the proposal would need an extra guarantee, such as a bounded vocabulary or a known partition (33 cases).
* **Formula** means the proposal relies on a particular representation, arithmetic identity or restructuring of the calculation (45 cases).

The three middle columns classify the proposed transfer by the main mechanism of its specialist. The final column includes secondary mentions. One program may contribute to two rows of that column.

| Mechanism | Main | Opaque | Declared | Formula | Either |
| --- | ---: | ---: | ---: | ---: | ---: |
| table | 34 | 3 | 11 | 20 | 48 |
| cache | 22 | 10 | 7 | 5 | 27 |
| incremental | 12 | 5 | 3 | 4 | 18 |
| factor | 11 | 0 | 1 | 10 | 29 |
| ranking | 8 | 1 | 4 | 3 | 21 |
| dependency | 5 | 2 | 3 | 0 | 18 |
| grouping | 5 | 0 | 3 | 2 | 9 |
| representation | 1 | 0 | 0 | 1 | 5 |
| pruning | 1 | 0 | 1 | 0 | 4 |
| algebra | 0 | 0 | 0 | 0 | 18 |
| batching | 0 | 0 | 0 | 0 | 1 |

## What to try first

Lookup tables lead in 34 applications. Of those, 20 would need application knowledge for the proposed transfer. A simple table over a declared range is a narrower, testable feature. It can reuse all answers for that range if a function is total and the setup cost can be spread over many requests. A sparse stream over a huge range can favor evaluating keys on demand instead.

For example, [cabinet assembly](../A/workload.py) factors costs before building a dense table. Simply enumerating the domain would still pay for thousands of independent calculations. [Garden displays](../I/workload.py) use a short byte table and a ranking threshold. An update that ties the final winner can still change the result if it promotes an earlier position.

## Trace a proposal

The identifier links to the source. Look up the same identifier in [patterns.json](patterns.json) for the exact proposal and test. Rebuild this index with `python3 -I -B -S report.py` and compare its output with this file. The category choices have no independent reviewer agreement score.

| Application | Main | Other | Access |
| --- | --- | --- | --- |
| [A](../A/workload.py) | table | factor | formula |
| [B](../B/workload.py) | incremental | batching | formula |
| [C](../C/workload.py) | grouping | ranking | formula |
| [D](../D/workload.py) | cache | factor | formula |
| [E](../E/workload.py) | grouping | factor | declared |
| [F](../F/workload.py) | ranking | representation | formula |
| [G](../G/workload.py) | cache | factor | declared |
| [H](../H/workload.py) | factor | table | formula |
| [I](../I/workload.py) | table | ranking | opaque |
| [J](../J/workload.py) | cache | pruning | declared |
| [K](../K/workload.py) | table | dependency | declared |
| [L](../L/workload.py) | ranking | table | declared |
| [M](../M/workload.py) | grouping | cache | declared |
| [N](../N/workload.py) | grouping | incremental | formula |
| [O](../O/workload.py) | factor | ranking | declared |
| [P](../P/workload.py) | cache | algebra | opaque |
| [Q](../Q/workload.py) | cache | dependency | formula |
| [R](../R/workload.py) | table | ranking | opaque |
| [S](../S/workload.py) | cache | representation | opaque |
| [T](../T/workload.py) | dependency | cache | opaque |
| [U](../U/workload.py) | cache | ranking | declared |
| [V](../V/workload.py) | table | algebra | formula |
| [W](../W/workload.py) | incremental | dependency | formula |
| [X](../X/workload.py) | incremental | ranking | opaque |
| [Y](../Y/workload.py) | cache | factor | opaque |
| [Z](../Z/workload.py) | grouping | table | declared |
| [AA](../AA/workload.py) | table | factor | formula |
| [AB](../AB/workload.py) | cache | algebra | formula |
| [AC](../AC/workload.py) | dependency | grouping | declared |
| [AD](../AD/workload.py) | ranking | table | opaque |
| [AE](../AE/workload.py) | cache | algebra | opaque |
| [AF](../AF/workload.py) | representation | incremental | formula |
| [AG](../AG/workload.py) | table | algebra | formula |
| [AH](../AH/workload.py) | cache | grouping | declared |
| [AI](../AI/workload.py) | incremental | table | opaque |
| [AJ](../AJ/workload.py) | ranking | cache | formula |
| [AK](../AK/workload.py) | cache | table | declared |
| [AL](../AL/workload.py) | table | factor | formula |
| [AM](../AM/workload.py) | table | ranking | declared |
| [AN](../AN/workload.py) | cache | algebra | opaque |
| [AO](../AO/workload.py) | incremental | algebra | formula |
| [AP](../AP/workload.py) | ranking | dependency | declared |
| [AQ](../AQ/workload.py) | table | algebra | declared |
| [AR](../AR/workload.py) | table | incremental | formula |
| [AS](../AS/workload.py) | factor | ranking | formula |
| [AT](../AT/workload.py) | table | factor | declared |
| [AU](../AU/workload.py) | incremental | table | declared |
| [AV](../AV/workload.py) | factor | ranking | formula |
| [AW](../AW/workload.py) | cache | algebra | opaque |
| [AX](../AX/workload.py) | factor | dependency | formula |
| [AY](../AY/workload.py) | factor | table | formula |
| [AZ](../AZ/workload.py) | cache | representation | opaque |
| [BA](../BA/workload.py) | cache | factor | opaque |
| [BB](../BB/workload.py) | factor | ranking | formula |
| [BC](../BC/workload.py) | table | factor | formula |
| [BD](../BD/workload.py) | factor | incremental | formula |
| [BE](../BE/workload.py) | cache | dependency | declared |
| [BF](../BF/workload.py) | table | factor | formula |
| [BG](../BG/workload.py) | table | dependency | formula |
| [BH](../BH/workload.py) | incremental | table | declared |
| [BI](../BI/workload.py) | cache | table | opaque |
| [BJ](../BJ/workload.py) | cache | dependency | declared |
| [BK](../BK/workload.py) | table | dependency | declared |
| [BL](../BL/workload.py) | table | factor | formula |
| [BM](../BM/workload.py) | incremental | table | declared |
| [BN](../BN/workload.py) | ranking | incremental | declared |
| [BO](../BO/workload.py) | incremental | table | opaque |
| [BP](../BP/workload.py) | table | algebra | declared |
| [BQ](../BQ/workload.py) | ranking | incremental | formula |
| [BR](../BR/workload.py) | table | algebra | formula |
| [BS](../BS/workload.py) | table | algebra | formula |
| [BT](../BT/workload.py) | table | pruning | declared |
| [BU](../BU/workload.py) | cache | factor | opaque |
| [BV](../BV/workload.py) | dependency | pruning | declared |
| [BW](../BW/workload.py) | dependency | ranking | opaque |
| [BX](../BX/workload.py) | table | cache | formula |
| [BY](../BY/workload.py) | dependency | table | declared |
| [BZ](../BZ/workload.py) | pruning | factor | declared |
| [CA](../CA/workload.py) | cache | factor | formula |
| [CB](../CB/workload.py) | incremental | dependency | formula |
| [CC](../CC/workload.py) | incremental | dependency | opaque |
| [CD](../CD/workload.py) | table | factor | formula |
| [CE](../CE/workload.py) | factor | table | formula |
| [CF](../CF/workload.py) | table | factor | declared |
| [CG](../CG/workload.py) | table | grouping | formula |
| [CH](../CH/workload.py) | table | algebra | formula |
| [CI](../CI/workload.py) | incremental | ranking | opaque |
| [CJ](../CJ/workload.py) | table | algebra | formula |
| [CK](../CK/workload.py) | table | algebra | formula |
| [CL](../CL/workload.py) | table | ranking | opaque |
| [CM](../CM/workload.py) | table | factor | declared |
| [CN](../CN/workload.py) | factor | grouping | formula |
| [CO](../CO/workload.py) | table | dependency | declared |
| [CP](../CP/workload.py) | table | algebra | formula |
| [CQ](../CQ/workload.py) | table | algebra | declared |
| [CR](../CR/workload.py) | factor | cache | formula |
| [CS](../CS/workload.py) | table | algebra | formula |
| [CT](../CT/workload.py) | cache | dependency | formula |
| [CU](../CU/workload.py) | ranking | representation | declared |
