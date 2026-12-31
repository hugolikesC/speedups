# Finding examples for a subject dictionary

A dictionary editor wants to count the ways readers can reach a quotation through a usage domain and a spelling. The generator builds an index from n annotated quotations. Most words have one meaning. Each meaning has one to eight quotations, with its primary topic more common than neighboring or broader tags. The last entry can be incomplete.

The domain catalog links to meanings through distinct domain assignments. A meaning selects its quotations and every observed spelling of its word. Results group by subject. A signed editorial verdict is multiplied by the domain priority, tag support capped at two and spelling preference. Neutral verdicts still count.

Each quotation has one to three domain assignments through its meaning and one to three spellings through its word. This bounds complete choices between n and 9n. The index treats spellings as interchangeable across meanings and ignores historical changes in usage.
