# Seasonal booklet printing

A club opens one branch each season. Every active branch orders the current
booklet with its own cover, so the printer charges a setup fee per branch
per issue. Each branch starts with the same order and adds a fixed number
of copies each season. The booklet gains one folded sheet of four pages
per issue. All prices are in cents.

For example, a branch starts with 40 copies and adds five each season.
Setup costs 300, a cover costs 20 and each folded sheet costs five.
Starting with three sheets, the first order costs 1,700 cents. The next
two cost 2,100 and 1,900, bringing the total to 5,700 cents.

In issue `i`, branch ages sum to `i*(i+1)/2`. Multiplying total copies by
the linear unit price and adding setup fees gives a cubic. The specialist
sums it exactly. The model excludes volume discounts and binding limits.

Run `python3 -IBS -bb check.py` to verify both calculations.
