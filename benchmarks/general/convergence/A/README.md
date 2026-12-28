# How much of the last page is occupied?

A report editor needs to know whether the next table or note will fit. Each history places a fragment after a known number of occupied lines on a page. Its answer is the occupied line count on the last page, in input order. The fragments are independent.

A page holds 60 fixed-height lines. Each block has already been measured and must stay together. Codes 0 through 11 place blocks of one through twelve lines respectively. A block that would overflow starts on the next page. Filling a page exactly leaves the state at 60. Code 12 is a form feed and starts an empty page from any state.

For example, a three-line paragraph after 57 lines fills the page. One more line would put the answer at 1. A form feed instead leaves the answer at 0, even at the very end of a fragment.

## Inputs and implementation

`cases(seed)` builds the same transition table for each seed and generates 128 fragments of 256 to 448 events. A fragment can begin on a fresh page or continue an earlier one. The mix includes single-line entries, short paragraphs and larger blocks. Each event has a one-in-200 chance of being an explicit page break.

`special` searches backward for the last form feed. That event maps every possible page occupancy to zero. The function copies only the bytes after it and applies their transitions in order from zero. With no form feed it processes the original bytes from the supplied starting state. A missing or early break adds a search while leaving most or all transitions to evaluate.

This rule depends on the form-feed code in this layout format. It cannot recover page counts or earlier block positions. Text wrapping, font measurement and splitting a long paragraph are outside the model.

Run `python3 -B check.py` to compare the transition table and the manual method with a separate calculation of available space. It checks both seeds, every sequence of up to two events from every starting state, empty input and previously returned answers.
