// Measure complete literal presence queries on trusted prepared documents.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"runtime"
	"slices"
	"time"
)

type operation func([][]byte, [][]byte) []uint64

var methods = []operation{matchDirect, matchOutside, matchD, matchG, matchR, matchV, matchAA, matchAE, matchAM, matchAN, matchAS, matchAY, matchBD, matchBH, matchBJ, matchBO, matchBP, matchBQ, matchBT, matchBU, matchBW, matchBY, matchCI, matchCJ, matchCO, matchCR}
var labels = []string{"Direct", "Outside", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type request struct {
	Label        string
	Files, Words [][]byte
	Want         []uint64
	Order        []int
}

func matchDirect(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	result := make([]uint64, len(files)*stride)
	for i, file := range files {
		row := result[i*stride : (i+1)*stride]
		for j, w := range words {
			if bytes.Contains(file, w) {
				row[j/64] |= uint64(1) << (j % 64)
			}
		}
	}
	return result
}

func matchOutside(files, words [][]byte) []uint64 {
	stride := (len(words) + 63) / 64
	result := make([]uint64, len(files)*stride)
	for j, w := range words {
		k := j / 64
		mask := uint64(1) << (j % 64)
		for i, file := range files {
			if bytes.Contains(file, w) {
				result[i*stride+k] |= mask
			}
		}
	}
	return result
}

func duplicate(items [][]byte) [][]byte {
	out := make([][]byte, len(items))
	for i, x := range items {
		out[i] = bytes.Clone(x)
	}
	return out
}

func same(a, b [][]byte) bool {
	return slices.EqualFunc(a, b, bytes.Equal)
}

func check(q *request, method operation) (why string) {
	defer func() {
		if recover() != nil {
			why = "panic"
		}
	}()
	f, w := duplicate(q.Files), duplicate(q.Words)
	actual := method(f, w)
	if !slices.Equal(actual, q.Want) {
		return "matrix"
	}
	if !same(f, q.Files) || !same(w, q.Words) {
		return "mutation"
	}
	// A second calculation must not reuse the first output.
	next := method([][]byte{[]byte("abc")}, [][]byte{[]byte("b")})
	if !slices.Equal(actual, q.Want) || !slices.Equal(next, []uint64{1}) {
		return "retention"
	}
	if len(actual) > 0 {
		actual[0] ^= 1
		if !same(f, q.Files) || !same(w, q.Words) || next[0] != 1 {
			return "alias"
		}
	}
	return ""
}

func measure(q *request) []int64 {
	times := make([]int64, len(q.Order))
	for i, k := range q.Order {
		fn := methods[k]
		start := time.Now()
		got := fn(q.Files, q.Words)
		times[i] = time.Since(start).Nanoseconds()
		if !slices.Equal(got, q.Want) || times[i] <= 0 {
			panic(q.Label + " " + labels[k])
		}
	}
	return times
}

func main() {
	if len(os.Args) != 2 || (os.Args[1] != "check" && os.Args[1] != "time") {
		panic("check or time")
	}
	runtime.GOMAXPROCS(1)
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 64<<10), 64<<20)
	output := json.NewEncoder(os.Stdout)
	if err := output.Encode(labels); err != nil {
		panic(err)
	}
	issues := map[string]string{}
	rows := 0
	for scanner.Scan() {
		var q request
		if err := json.Unmarshal(scanner.Bytes(), &q); err != nil {
			panic(err)
		}
		if len(q.Want) != len(q.Files)*((len(q.Words)+63)/64) {
			panic("shape")
		}
		if os.Args[1] == "check" {
			for k, fn := range methods {
				if issues[labels[k]] != "" {
					continue
				}
				if why := check(&q, fn); why != "" {
					issues[labels[k]] = q.Label + " " + why
				}
			}
		} else {
			if err := output.Encode(measure(&q)); err != nil {
				panic(err)
			}
		}
		rows++
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
	if os.Args[1] == "check" {
		if err := output.Encode(issues); err != nil {
			panic(err)
		}
	}
	if err := output.Encode(rows); err != nil {
		panic(err)
	}
	fmt.Fprintln(os.Stderr, "Checked", rows, "matrices")
}
