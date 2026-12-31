# Reading affine assignments with packed integer rows

The reader splits each line at the equals sign. Commas separate simultaneous assignments because the expression grammar forbids commas inside parentheses. A stack saves unfinished sums and products at each opening parenthesis. Every right side uses the old bindings. Only after the whole line is read do later lines see its updates.

Each variable starts as a distinct power of B = 2⁴⁰, descending from Bᵈ to B in input order for d variables. The constant term occupies the units position. Addition and subtraction preserve this encoding. Every multiplication has a constant factor, so it scales the entire row. Exact integer arithmetic lets oversized temporary coefficients cancel before decoding.

Adding 2³² to each final field puts every permitted coefficient and offset between zero and B. Reading each field's low 32 bits as a signed integer recovers the original value. The reader assumes valid input and the stated magnitude bound. It builds no reusable plan and never executes the source.
