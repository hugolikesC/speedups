# Ordered summaries for editable bytes

`make(initial, scan, merge)` creates an independent editor. `value()` returns the cached summary. `replace(start, stop, data)` replaces the half-open byte range in the current document and returns its complete updated summary.

```python
from engine import make

def scan(data):
    return data.count(b"\n")

def merge(left, right):
    return left + right

editor = make(b"a\nb", scan, merge)
assert editor.value() == 1
assert editor.replace(2, 3, b"b\nc") == 2
assert editor.replace(1, 4, b"") == 0
```

Use plain bytes and valid current offsets. The callbacks must be pure and total, with `scan(a + b) == merge(scan(a), scan(b))` for every split. Merge must be associative and can depend on order. Summaries must be immutable. The engine keeps validity flags separate from the summaries, so `None` can represent any result.

## Where work is saved

The editor starts with a balanced binary rope. Each leaf holds a byte string. Each parent stores its byte length, height and ordered summary. Initial pages have a target of 4 KiB and a cap of 64 pages per partition. A splice drops covered subtrees, exposes the two cut edges and joins the surviving pieces around the new bytes. AVL rotations preserve leaf order. New nodes are folded only after the final shape is known.

If the two cut fragments and the new bytes fit in 256 bytes, they share an edit window. Otherwise a small insertion keeps up to 48 bytes on each side, and an insertion over 160 bytes stands alone. A further edit inside the window detaches its path and folds the untouched siblings into a prefix and a suffix. Replacing the same field again can isolate its margins once, leaving only the incoming bytes to scan. An empty window is a cursor and contributes no operand.

An insertion at either end of a nonempty document needs one scan of the inserted bytes and one ordered merge with the saved answer. End pieces wait outside the tree. The editor folds them into an active prefix or suffix on demand. A batch of 32 inserts totaling at most 4 KiB can be packed together, keeping separate groups on each side of the already folded boundary. Prepends enter in reverse document order.

## Work counts

Run `python3 -B -bb -W error check.py` using Python 3.10+ and the standard library. The checks compare opaque, order-sensitive results against complete rescans. They cover interleaved instances, cursor movement, resizing, endpoint batches and retained answers. On CPython they also check release with cyclic collection disabled.

The table counts callback work for a 65,536-byte starting document and 96 edits, including setup. Each full-rescan control makes 97 scans and zero merges. The mixed case uses seed 1 and removes and inserts up to 47 bytes per edit.

| Edits | Full-rescan bytes | Editor scan bytes | Scans | Merges |
|---|---:|---:|---:|---:|
| Change one fixed byte | 6,356,992 | 69,823 | 116 | 216 |
| Alternate one-byte end inserts | 6,361,648 | 65,632 | 112 | 111 |
| Mixed positions and lengths | 6,352,870 | 219,003 | 315 | 878 |
| Rewrite every byte | 6,356,992 | 6,356,992 | 112 | 15 |

The mixed case sends about 3.45% of the full-rescan volume to the scanner, at the cost of 878 merges. These counts give no elapsed-time estimate. The whole-document case saves no scan bytes and adds setup calls. Cheap scans or costly merges can also favor direct recomputation.

## Bounds and limits

Reading the result costs constant time. In an open window with no waiting end pieces, an ordinary patch scans at most 256 bytes and uses at most two merges. A larger isolated replacement can scan its entire payload. Opening or leaving a window takes work along a tree path.

With L indexed leaves, an ordinary splice visits O(log(L + 1)) levels plus the work for inserted bytes, exposed leaf fragments and released nodes. A large paste can remain one leaf. Its first interior edit may rescan all surviving bytes of that leaf. A jump after many end inserts can also require linear work to assemble the waiting pieces. A single edit can therefore be linear in the document size.

Raw storage and the number of retained summary references scale linearly with the current document. The memory used inside each opaque summary depends on the callbacks. The tree has no parent links, and retained byte slices do not pin a deleted backing buffer.
