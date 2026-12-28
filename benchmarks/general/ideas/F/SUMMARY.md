# Index an ordered search on the second visit to each row

A program reads JSON configuration rules in priority order. Several rules can define the same setting, so the first definition wins. A missing setting sends the parser through the entire list. Building a dictionary during that search would keep every key, even if the script ends there or all later requests match near the top.

Index each row only when a second search reaches it. Setup reads the length and stores a few references and counters. The first query scans directly without allocating a table. The second search starts at the first row. As it scans the part already seen, it adds each key before testing for a match. The dictionary keeps the earliest position for each key.

On later requests, consult the dictionary first. A hit identifies the winning row. A miss rules out the entire indexed prefix, so continue scanning immediately after it. Add rows while the scan overlaps an earlier search. When you reach a new row, parse and test it without storing the key. Stop at the first match. The program needs no prediction of future requests.

## Why two counters suffice

Define the depth of a query as the number of rows a direct search would inspect, including the winner or every row on a miss. All direct searches start at the first row. The greatest depth marks the end of the visited prefix. The second greatest covers exactly the rows reached at least twice and marks the end of the index. Count equal depths separately and fill missing depths with zero.

Track these two depths after each query. Rows reached by one direct search get one visit. Those reached by two or more get two visits and one index addition each. With indexing enabled throughout, total row examinations equal the sum of the two largest depths. The number of additions equals the second largest depth. The first possible saving in visits comes on query three.

## What the counts show

In `experiment.py`, four requests over 512 synthetic rules start with a miss, then match rows 25, 17 and 29, counting from one. Direct search parses 583 rows. Delayed indexing parses 512 rows on the first request, 25 on the next, none on the third and four on the last. The total is 541 parses, 29 dictionary insertion attempts and two lookups. Indexing on the first visit parses 512 rows and retains 512 entries. Delaying the index trades 29 extra parses for 483 fewer entries.

With a miss followed by matches at rows 480, 496 and 464, direct search parses 1,952 rows. Delayed indexing parses 1,008 and makes 496 insertion attempts. Two distinct misses cost 1,024 parses either way. Delayed indexing also inserts 512 keys. These counts describe particular inputs. The value of the avoided parses must cover allocation, hashing, lookups and eventual disposal.

## Costs and limits

Use a stable sequence with random access and run one query at a time. Key extraction and matching must give a consistent result on every input without side effects. Keys must stay valid. Equality must be an equivalence relation and equal keys must hash alike. Rebuild after changes to data or matching rules. A calendar can index just the slots that set new capacity records. Binary search finds the first qualifying slot if capacities have a total order.

A word index can add many keys per row. On four requests over 32 paragraphs of 64 words each, delayed indexing made 64 visits against 127 for direct search and attempted 2,048 word insertions. An eight-word limit disabled indexing before the first insertion and restored the 127 visits.

An extension in `trial.py` tests changing data. An editor locates wrapped lines, a planner finds when inventory first meets an order and a scheduler chooses the first server with enough memory. This variant keeps row measurements and updates or discards affected record highs after edits. It can switch to an index of blocks when repairs become costly. An adverse inventory case combines deep searches with corrections near the start.
