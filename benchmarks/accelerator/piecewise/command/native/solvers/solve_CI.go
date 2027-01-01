package main

import "math/big"

func solveCI(n int64, e []any) *big.Int {
	inner := e[6].([]any)
	outer := inner[6].([]any)
	// The lens is centered at the lower midpoint. Both rings share
	// the exact linear coefficient -2*focus. All coordinates fit in n.
	center, focus := (n-1)/2, -num(inner, 3)/2
	// Completing the square gives the squared half-width on this row.
	visible := root(center*center - num(e, 4))
	square := focus * focus
	near := root(square - num(inner, 4))
	far := root(square - num(outer, 4))

	// The centered lens fits the row. Its half-width is at least the
	// radius minus the vertical offset, which covers the focus shift.
	// Each intersection spans the shorter interval or the facing ends.
	width := 2*visible + 1
	edge := visible + 1 - max(focus-center, center-focus)
	inside := min(width, 2*near+1, edge+near)
	shoulder := min(width, 2*far+1, edge+far)

	// Add only the extra samples in each nested band, at most 16 per pixel.
	high, medium, low := num(inner, 5), num(outer, 5), num(outer, 6)
	return big.NewInt(width*low + shoulder*(medium-low) + inside*(high-medium))
}
