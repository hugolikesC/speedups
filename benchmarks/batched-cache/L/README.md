# Proofing a bilingual programme and an illustrated index

[The two workloads](cases.py) use invented venues, schedules and catalogue entries. Each request string contains all the information needed for one result. A local seeded generator builds every batch before evaluation.

## Visit labels

A programme gives each of seven exhibition spaces one page per week for six weeks. Each page lists regular activities and a visiting workshop. Every listing needs an English and a French room label with a time allowance. Different events often use the same label. Dates and activity titles appear elsewhere on the page.

An ID such as `fr|75|Impression & reliure` supplies the language, duration in minutes and localized room name. The evaluator escapes the name and writes an HTML fragment. It chooses singular or plural hours and minutes, omits zero units and uses a drop-in message for a zero duration. The two sentence templates assume the room names have already been translated.

## Index ruler

A copy editor pastes 32 sheets of 72 plate references each, including a header on every sheet. A second batch contains only the lines changed to reference foldouts. Some corrections are undone, bringing back the previous text as another batch.

Each ID is a complete tab-separated line. Its integer result is the zero-based position just after the final visible character. Trailing spaces and tabs do not count. Internal tabs advance to the next multiple of eight columns. This assumes single-line, monospaced ASCII. Plate numbers make most inputs distinct even when their widths match, and the ruler calculation itself is inexpensive.

| Seed | Workload | Batches | Requests | Distinct IDs |
|---:|---|---:|---:|---:|
| 131047 | l-visit-labels | 42 | 1,274 | 130 |
| 131047 | l-index-ruler | 71 | 2,974 | 2,836 |
| 700823 | l-visit-labels | 42 | 1,312 | 120 |
| 700823 | l-index-ruler | 73 | 3,048 | 2,862 |

## Check

Use Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

The checks parse the generated markup, recover durations from both languages and count columns one character at a time. They also verify seeded replay, repeated requests and exact result types.

```python
from cases import cases

for name, evaluate, batches in cases(131047):
    answers = [[evaluate(request) for request in batch] for batch in batches]
    print(name, len(answers), sum(map(len, answers)))
```
