# Extra reading time for paired page reviews

How much extra reading time would we budget for comparing every candidate page with each shorter reference page? The estimate allows three seconds per surplus line. It measures the length gap alone. It excludes setup and cannot tell which lines changed. Identical lengths contribute zero. Using the same collection twice counts each unequal pair once, with the longer page as the candidate.

For equal tables, the specialist sorts line counts. Each count contributes positively once per earlier position and negatively once per later position. Ties cancel. For different tables it sorts the smaller side and builds prefix sums. Swapping sides and negating both counts preserves the gap. Binary search finds how many smaller values to subtract in bulk. Duplicate rows retain their multiplicity.
