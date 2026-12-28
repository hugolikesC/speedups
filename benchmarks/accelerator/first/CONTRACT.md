# First use with no training

Can a single implementation beat an ordinary Python loop on its very first job? We will test the first batch by itself and a complete sequence of batches. All scratch space, indexes, decisions, callback evaluations, ranking and construction of the answer belong inside the call. No preliminary runs, trained models, saved profiles, prebuilt lookup tables or state from another call are available. A separate study will examine interpreter startup and imports.

## The task

Each entry provides the following Python 3.10+ interface.

~~~python
def run(score, post, k, payload):
    ...
~~~

The payload is a pair `(initial, frames)`. All its containers are plain tuples. Initial is a sequence of distinct `(name, value)` pairs. An empty initial sequence means a plain map using `score(item)`. Otherwise `score(item, read)` can use `read(name)` to observe the current value of any existing field. Which fields it reads may depend on the item or on earlier reads. A caller never keeps a reader beyond the score call.

A frame is `(changes, items)`. Apply each absolute replacement in changes to the fixed field set before computing the frame. No field occurs twice in the same changes. A plain map has no changes. Items may repeat. For any position the result is `post(score(...))`. Names are nonempty plain strings. Items, field values, scores and transformed values are plain integers of either sign and arbitrary precision. Both callbacks are pure, total and independent of object identity. All these facts are promises by the caller, so entries may omit checks.

Return a tuple with one tuple per frame. For `k=0` return all transformed values in order. For positive k, return the indices of the k highest transformed values with earlier positions winning ties. Every frame contains at least k items. The empty job, empty unranked batches and duplicate items are valid. Inputs must remain unchanged.

For example, using the identity for both stages with `k=2` and `payload=((), (((), (4, 7, 4)),))` must produce `((1, 0),)`.

## What qualifies

Each entry is a short general-purpose implementation, its own differential check and an explanation of when the idea fails. It uses only the Python standard library. It cannot inspect function code, infer the identity of an application, call the callbacks on invented inputs or read from a previous job. Only the current input and the work it has already done are available to guide decisions. No timing or input labels are available to the algorithm.

This comparison is about overhead on valid data. A checked public API with richer behavior must be measured directly. The [earlier application suite](../README.md) supplies independent generators and handwritten controls, including a specialist that can exploit application knowledge.
