package main

import "math/big"

type gridSolver func(int64, int64, []Rule, [10]int64, Quartic) *big.Int

var methods = []gridSolver{gridD, gridG, gridR, gridV, gridAA, gridAE, gridAM, gridAN, gridAS, gridAY, gridBD, gridBH, gridBJ, gridBO, gridBP, gridBQ, gridBT, gridBU, gridBW, gridBY, gridCI, gridCJ, gridCO, gridCR}

func calculate(q *request, fn gridSolver, fourth Quartic) *big.Int {
	return fn(q.N, q.H, q.Rules, q.C, fourth)
}

func single() request {
	return request{N: 9, H: 6, C: [10]int64{1}, Want: "54"}
}
