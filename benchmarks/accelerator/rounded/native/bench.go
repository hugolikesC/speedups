// Verification and timing only for generated inputs from the study.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"runtime"
	"testing"
	"time"
)

type solver func(int64, int64, int64, int64, [10]int64) *big.Int

var choices = []solver{solveD, solveG, solveR, solveV, solveAA, solveAE, solveAM, solveAN, solveAS, solveAY, solveBD, solveBH, solveBJ, solveBO, solveBP, solveBQ, solveBT, solveBU, solveBW, solveBY, solveCI, solveCJ, solveCO, solveCR}
var names = []string{"D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type request struct {
	Label      string
	N, A, B, D int64
	Weights    [10]int64
	Want       string
	Plan       []int
}

func verify(q request, failures map[string]int) {
	for k, calculate := range choices {
		name := names[k]
		func() {
			defer func() {
				if err := recover(); err != nil {
					if failures[name] < 3 {
						fmt.Fprintln(os.Stderr, q.Label, name, err)
					}
					failures[name]++
				}
			}()
			value := calculate(q.N, q.A, q.B, q.D, q.Weights)
			if value == nil || value.String() != q.Want {
				panic(fmt.Sprintf("got %v, expected %s", value, q.Want))
			}
			// A later call must never mutate the previous result.
			next := calculate(4, -8, 14, 5, [10]int64{9})
			if next == nil || next.Cmp(big.NewInt(36)) != 0 || value.String() != q.Want {
				panic("answer depends on later call")
			}
		}()
	}
}

var sink *big.Int

func record(q request, allocations bool) []int64 {
	values := make([]int64, len(q.Plan))
	for i, k := range q.Plan {
		calculate := choices[k]
		if allocations {
			values[i] = int64(testing.AllocsPerRun(12, func() {
				sink = calculate(q.N, q.A, q.B, q.D, q.Weights)
			}))
		} else {
			start := time.Now()
			sink = calculate(q.N, q.A, q.B, q.D, q.Weights)
			values[i] = time.Since(start).Nanoseconds()
		}
		if sink == nil || sink.String() != q.Want {
			panic(q.Label + " " + names[k])
		}
	}
	return values
}

func main() {
	if len(os.Args) != 2 {
		panic("expected check, time or allocations")
	}
	runtime.GOMAXPROCS(1)
	scanner := bufio.NewScanner(os.Stdin)
	w := bufio.NewWriter(os.Stdout)
	enc := json.NewEncoder(w)
	if err := enc.Encode(names); err != nil {
		panic(err)
	}
	failures := make(map[string]int)
	count := 0
	for scanner.Scan() {
		var q request
		if err := json.Unmarshal(scanner.Bytes(), &q); err != nil {
			panic(err)
		}
		switch os.Args[1] {
		case "check":
			verify(q, failures)
		case "time", "allocations":
			if err := enc.Encode(record(q, os.Args[1] == "allocations")); err != nil {
				panic(err)
			}
		default:
			panic("unknown mode")
		}
		count++
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
	if err := enc.Encode(count); err != nil {
		panic(err)
	}
	if err := w.Flush(); err != nil {
		panic(err)
	}
	if len(failures) > 0 {
		fmt.Fprintln(os.Stderr, failures)
		os.Exit(1)
	}
}
