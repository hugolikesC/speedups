# Sorting only the tied groups

A dictionary stores the first row for each primary key. Checking whether it grew distinguishes a new key from a second appearance of the same row. Only repeated keys get lists, which retain input order.

Visiting primary keys in ascending order puts the groups in sequence. A stable secondary sort preserves complete ties. With one place left, the first minimum wins. Single rows and groups beyond the cutoff need no secondary keys.

The dictionaries take extra space and can be costly when keys collide or secondary keys are cheap. A short prefix can still require sorting all distinct keys and an entire large group at the cutoff.
