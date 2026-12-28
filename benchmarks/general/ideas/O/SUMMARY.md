# Sharing local calculations across distinct requests

A cabinet planner combines two depth options for each of eight bays into 256 distinct designs. It lists the parts and cost for each bay. A cache keyed by the whole design gets no hits. The third bay has a fixed width, so only its depth affects shelf dimensions. Two shelf calculations cover all 256 designs.

The same reasoning applies to a quote with a changing tax rate, a print preview with variable line widths and an image editor with a shared black point. Look for stages whose inputs repeat while other parts of the request keep changing.

## How to recognize shared work

Use a fixed acyclic graph of calculations, fixed output fields and a ready queue of edits. Apply all writes in each request together. Each source history forms a column. Collapse adjacent identical input snapshots and record where each run ends. A change followed by a reversal still produces two replies.

Number the distinct values in each column in order of first appearance. Depths of 300, 450 and 300 millimetres become 0, 1 and 0. A column containing oak, pine and oak gets the same codes. Store the sequence once and keep a separate value table for each column.

At each stage, group requests by the combination of codes on its inputs. Use only combinations that occur. Constants and duplicate sequences add no distinctions. Two stages that use the same set of sequences can share this grouping even if their arguments appear in different orders. Restore each stage's own argument order and values before calling it.

Within a group, each argument has the same value in every request. A deterministic function gives one result for the group. When groups produce equal results, give them the same code for downstream stages. Repeating this argument through the graph establishes one call per distinct argument tuple at each stage. Decode the requested fields and expand the saved runs to return every answer in order.

## What the counts show

The four example pipelines in `experiment.py` cover 688 requests across invoices, page layouts, image tiles and cabinets. Rebuilding on each changed snapshot took 33,468 stage calls. Propagating changes only to affected stages and stopping at equal results took 15,798. Grouping and per-stage memoization each made 2,809 calls.

Memoization read 31,117 parent values for keys. Grouping read 7,612 parent values for calls and separately processed code sequences. Sharing groups across stages put 17,766 codes into joint keys, compared with 22,746 when rebuilding them at each stage. Of 13,280 requested fields, grouping materialized 7,145 and memoization 6,842. Both reused earlier replies. These observations give no guarantee about overall cost.

## Costs and limits

Each queue starts cold. Building and hashing a code sequence takes work proportional to its length. The evaluator stores values, groupings and result mappings until the queue ends. With many unrelated patterns, storage can grow with the product of stage count and snapshot count. Cheap functions can cost less than this bookkeeping.

Individual columns can repeat while every pair is unique. On a grid of 144 such requests, grouping and change propagation both made 576 calls. Grouping retained 600 value slots against six current slots for propagation.

Functions must return a value for every input, act deterministically and have no side effects. Use integers, strings, bytes, None or shallow immutable tuples with consistent types and stable equality and hashing. Equal values must be interchangeable to functions and observers. If an edit depends on an earlier answer, end the queue there.

## A narrower application

In `trial.py`, a stencil selects pixels, a parcel calculator adds fees and a scheduler finds a room and two hosts free for an hour. They pack byte columns into integers after table lookups. Carries between bytes would corrupt adjacent records. Short lighting console packets test when an equality check can skip this work.
