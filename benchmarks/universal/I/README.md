# Editing and search batches

Run `python3 -B check.py` with Python 3.10 or later. The check compares direct execution with a fresh dictionary for each batch. It also checks object freshness, preservation of inputs, formatting examples and reuse counts.

`cases(seed)` yields three tuples containing a name, a single-item function, a factory for fresh input lists and an optional key function. An integer seed reproduces the contents and order. Each factory starts its own local random sequence. When the key function is absent, use the item itself.

| Batch | Work per item | What affects reuse |
|---|---|---|
| `i-trim` | Remove trailing spaces and tabs from 2,048 numbered task lines. Keep leading indentation. | Every line has a different number. Most are already clean, so building a dictionary can add substantial overhead. |
| `i-review-wrap` | Wrap 384 comments into hanging bullets at two column widths. Whitespace-only comments give `None`. | The records are mutable lists. Text and width form the key. The source line number is used only for navigation. Repeated templates and personalized notes occur in different proportions across sections. |
| `i-catalog` | Decode 768 UTF-8 labels, decompose accents, keep ASCII letters and digits, lowercase and collapse punctuation into word boundaries. | Each of 64 labels occurs twelve times as separate byte strings. Equal content can avoid repeated normalization. |

The review text uses ASCII with short words, so character counts suffice for wrapping. Wider Unicode glyphs and splitting long tokens are outside this example. The search transform is deliberately lossy and limited to Latin catalog labels. It can discard letters from other writing systems.

```python
from cases import cases

for name, fn, make_items, key in cases(17):
    items = make_items()
    answers = [fn(item) for item in items]
    print(name, len(answers))
```
