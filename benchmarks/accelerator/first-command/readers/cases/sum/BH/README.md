# Reading freight movements at two docks

Each row records elapsed minutes, item number, signed carton count and signed mass in grams. Arrivals are positive and departures negative.

An idle shift has two empty tables. A midnight transfer uses escaped dock names in reverse order, negative zero for time and both mass limits. An indented receiving log reverses a miscount and records the corrected quantity. The compact export covers eight shifts. Each arrival leaves through the other dock 45 minutes later, filling both tables to 16,384 rows.

Four faulty exports omit closing delimiters, pad an item number with zeros, exceed the mass limit by one gram or include one extra arrival. The checker decodes each document, verifies unique names and exact types, compares every valid row and distinguishes syntax errors from invalid values or table lengths.
