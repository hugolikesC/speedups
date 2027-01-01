// Run on trusted, independently generated study inputs only.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"reflect"
	"runtime"
	"slices"
	"testing"
	"time"
)

type solver func(*problem, *node) *big.Int

func original(p *problem, tree *node) *big.Int { return p.sum(tree) }

var selected solver = original
var choices = []solver{original, fastD, fastG, fastR, fastV, fastAA, fastAE, fastAM, fastAN, fastAS, fastAY, fastBD, fastBH, fastBJ, fastBO, fastBP, fastBQ, fastBT, fastBU, fastBW, fastBY, fastCI, fastCJ, fastCO, fastCR}
var names = []string{"Original", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type request struct {
	Label   string
	Problem json.RawMessage
	Want    string
	Plan    []int
}

func decode(job json.RawMessage) (problem, *node) {
	var pair []any
	dec := json.NewDecoder(bytes.NewReader(job))
	dec.UseNumber()
	if err := dec.Decode(&pair); err != nil {
		panic(err)
	}
	n, ok := number(pair[0], big.NewInt(maxLength))
	if !ok || n.Sign() < 0 {
		panic("length")
	}
	p := problem{length: n.Int64(), cuts: []int64{n.Int64()}}
	tree, err := p.parse(pair[1], 1)
	if err != nil {
		panic(err)
	}
	return p, tree
}

func fresh(p problem) problem {
	p.cuts = slices.Clone(p.cuts)
	return p
}

func verifyOne(q *request, p problem, tree, copyTree *node, id int) (err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("panic %v", r)
		}
	}()
	clone := fresh(p)
	result := choices[id](&clone, tree)
	if result == nil || result.String() != q.Want {
		return fmt.Errorf("got %v instead of %s", result, q.Want)
	}
	if p.length != clone.length || p.count != clone.count {
		return fmt.Errorf("modified metadata")
	}
	// Overwrite all words that could be shared with a coefficient.
	result.Xor(result, big.NewInt(137))
	if !reflect.DeepEqual(tree, copyTree) {
		return fmt.Errorf("modified or aliased tree")
	}
	if one.Cmp(big.NewInt(1)) != 0 || maxCoefficient.String() != "1000000000000000000000000000000" {
		return fmt.Errorf("modified constants")
	}
	return nil
}

func verify(q *request, failures map[string]int) {
	p, tree := decode(q.Problem)
	_, copyTree := decode(q.Problem)
	for id, name := range names {
		if err := verifyOne(q, p, tree, copyTree, id); err != nil {
			if failures[name] < 3 {
				fmt.Fprintf(os.Stderr, "%s %s %s\n", name, q.Label, err)
			}
			failures[name]++
			p, tree = decode(q.Problem)
		}
	}
}

func measure(q *request) []int64 {
	p, tree := decode(q.Problem)
	times := make([]int64, len(q.Plan))
	for i, k := range q.Plan {
		id := k % len(choices)
		selected = choices[id]
		var result *big.Int
		var err error
		if k < len(choices) {
			copyP := fresh(p)
			start := time.Now()
			result = selected(&copyP, tree)
			times[i] = time.Since(start).Nanoseconds()
		} else {
			start := time.Now()
			result, err = solve(bytes.NewReader(q.Problem))
			times[i] = time.Since(start).Nanoseconds()
		}
		if err != nil || result == nil || result.String() != q.Want || times[i] < 0 {
			panic(fmt.Sprintf("%s %s %v %v", q.Label, names[id], err, result))
		}
	}
	return times
}

var sink *big.Int

func allocations(q *request) []int64 {
	p, tree := decode(q.Problem)
	times := make([]int64, len(q.Plan))
	for i, k := range q.Plan {
		selected = choices[k%len(choices)]
		copyP := fresh(p)
		times[i] = int64(testing.AllocsPerRun(12, func() {
			if k < len(choices) {
				copy(copyP.cuts, p.cuts)
				sink = selected(&copyP, tree)
			} else {
				var err error
				sink, err = solve(bytes.NewReader(q.Problem))
				if err != nil {
					panic(err)
				}
			}
		}))
		if sink == nil || sink.String() != q.Want {
			panic(q.Label)
		}
	}
	return times
}

func main() {
	if len(os.Args) != 2 {
		panic("expected check, time or allocations")
	}
	runtime.GOMAXPROCS(1)
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 131072), 1<<20)
	w := bufio.NewWriter(os.Stdout)
	encoder := json.NewEncoder(w)
	if err := encoder.Encode(names); err != nil {
		panic(err)
	}
	failures := make(map[string]int)
	count := 0
	for scanner.Scan() {
		var q request
		if err := json.Unmarshal(scanner.Bytes(), &q); err != nil {
			panic(err)
		}
		var values []int64
		switch os.Args[1] {
		case "check":
			verify(&q, failures)
		case "time":
			values = measure(&q)
		case "allocations":
			values = allocations(&q)
		default:
			panic("unknown mode")
		}
		if values != nil {
			if err := encoder.Encode(values); err != nil {
				panic(err)
			}
		}
		count++
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
	if err := encoder.Encode(count); err != nil {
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
