# A museum print queue for display labels

Staff need up to k replacement headers after each catalogue update. A gallery qualifies if it is open or will open within seven days. An exhibit needs an approved title. Each eligible label should read `room / title`. For example, approving a new title changes the text on an entrance panel, several case signs and many object captions at once.

The setup contains galleries, exhibits, labels and k. Each table uses its fixed zero-based positions as IDs.

* A gallery stores its room name and nonnegative days until opening. Zero means open and `None` means unscheduled.
* An exhibit stores a gallery ID and a title, with `None` for a withheld proof.
* A label stores an exhibit ID, kind and observed text. Kind 3 is an entrance panel, 2 a case sign and 1 an object caption. Missing text is `None`.
* A frame supplies three batches of ID and replacement pairs for dates, proofs and observed text in that order. Each batch names valid IDs at most once. All edits take effect together. Dates fit signed 64-bit integers. The fixed k ranges from one to the label count.

Missing headers score twice their kind. Outdated ones score one point less. Matching and ineligible labels score zero. Each reply lists positive jobs as `(label ID, score, new text)`, highest score first, with lower IDs winning ties. The direct implementation visits labels in ID order and keeps up to k jobs in each of six priority buckets.

The integrated version builds a graph with a shared schedule decision per gallery and one header per exhibit. A date change from five to two days can leave every header untouched. A changed header identifies all copies through a table built at setup. Combining these IDs with survey edits ensures a label affected twice receives one final score. The ranking accepts only changed scores. Replies always use the latest headers, even when a revised title leaves a stale label at the same priority.

Local frames model small proof and survey batches. Turnover models a bulk rehang with many new observations and schedule changes. Building the graph, copy lists and ranking takes work up front. Comparing graph outputs can visit every exhibit. Broad edits can reach most labels and force a fresh ranking. The direct bucket scan needs little bookkeeping and can stop after finding k missing entrance panels.
