package main

import "math/big"

type pairSolver func(int64, Line, string, Line, [10]int64, [10]int64, Quartic) *big.Int

var methods = []pairSolver{pairedD, pairedG, pairedR, pairedV, pairedAA, pairedAE, pairedAM, pairedAN, pairedAS, pairedAY, pairedBD, pairedBH, pairedBJ, pairedBO, pairedBP, pairedBQ, pairedBT, pairedBU, pairedBW, pairedBY, pairedCI, pairedCJ, pairedCO, pairedCR}

func calculate(q *request, fn pairSolver, fourth Quartic) *big.Int {
	return fn(q.N, q.Left, q.Relation, q.Right, q.C, q.Other, fourth)
}

func single() request {
	return request{N: 8, Left: Line{1, 0, 2}, Right: Line{1, -1, 2}, Relation: ">", C: [10]int64{7}, Want: "28"}
}
