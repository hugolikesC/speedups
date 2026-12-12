# Which check should run first?

Three checks must all pass before a row qualifies. Test them in any order and stop after the first failure. This can save time even when every row is new. In a search for Python function signatures, checking length and looking for an arrow before attempting a regular expression cut the median time from 20.02 ms to 4.83 ms. Our automatic method took 5.29 ms, including the time it spent figuring out what to do.

The change is safe when the tests always finish, return Booleans and have no side effects or dependencies on each other. A test that would raise an error unless another has already passed needs a different contract. The result here is a list of the original objects in order, including repeated references. An acceptance needs three true results. A rejection needs one false result.

## Selection before the final batches

We compared every fixed order of three conditions, an initial sample of up to 96 rows and three more automatic methods. All ten passed two correctness screens. Each automatic method could observe only the results and costs of calls on the supplied rows. Every call counted, including those used to choose an order. No method could run a test twice on one position.

We chose A on twelve batches. Its geometric mean of the best fixed time divided by its own time was 0.961103. B scored 0.960768. The difference is tiny. On a repeat with a second seed F came first. We kept A because the decision had already been made. On long inputs A can sample two short windows partway through the list and pack each set of answers into bits. Intersections show how often two tests pass together. The remaining scan uses nested filters and inserts the saved matches at the original positions.

The first six new batches had a combined median time of 18.291 ms in the supplied order. Adding the individual medians for A gave 14.886 ms. One fixed order chosen with hindsight for that whole set took 17.998 ms. Choosing a different fixed order for each batch brought it down to 14.554 ms. With the second seed the corresponding totals were 18.184, 14.641, 18.004 and 14.321 ms.

A beat the original order on three of six batches in each run. It beat the best fixed order for each batch on zero of six in both runs. The geometric means against that stronger comparison were 0.957 and 0.959. On rail bookings A avoided enough seat checks to cut 4.58 ms to 1.95 ms. On a stream of just 144 rows it spent 22.48 microseconds against 19.69 for the fastest fixed order. The biggest total gain came from rail.

B scored highest among automatic methods on both final runs, taking 13.894 and 13.807 ms in total. This is an observation after opening the test inputs. Counting B as the selected method would overstate the evidence.

## A separate source search

We used 70,313 nonempty lines in 479 Python and Markdown files from an earlier public revision of this repository. Three text searches looked for long annotated signatures, table rows reporting time and lines with many words. Reading Git objects and building the lists were outside the timer. The two runs use the same source snapshot. With one median per query, the original order took 62.38 and 61.97 ms. A took 45.57 and 45.95 ms. The best fixed order per query took 45.59 and 45.96 ms. Those differences in the totals are too small to rely on.

Most of the improvement came from the signature search. The search for timing rows actually slowed down in both runs. If a known order already rejects most rows cheaply, use it directly.

## Checking the evidence

Run `python3 -B report.py` in this directory to rebuild the tables from all six runs. Each median covers 20 full calls on CPython 3.15 with warm inputs. Rotation balanced the positions of the ten methods. It did not balance which method ran immediately before another. Call counts come from a separate instrumented pass. The fixed methods use comprehensions while A can use built-in filters, so loop costs also affect the comparison.
