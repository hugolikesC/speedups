# Searching archived maintenance labels

A workshop archives 64-byte printer records. Each holds a two-byte ticket number, equipment tag, task and status, followed by zero padding. Adjacent labels usually concern the same machine. The archive may end partway through a label.

Each review selects a random label and shuffles six searches. Three cover the archive or at least half of it, looking for an equipment tag, a copied byte fragment and an absent crane tag from another workshop. The others check the task, padding and status within a label or shorter selection.

Runs of zero bytes allow overlapping matches. This model uses fixed record widths and a small vocabulary, with no damaged records.
