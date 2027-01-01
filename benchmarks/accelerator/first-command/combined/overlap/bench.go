//go:build speedups_study

// Compare first-occurrence tables. Inputs are bounded read-only request lines.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"runtime"
	"testing"
	"time"
)

type grouping func([][]byte, *[128]uint8)

var methods = []grouping{basicMap, repeatD, repeatG, repeatR, repeatV, repeatAA, repeatAE, repeatAM, repeatAN, repeatAS, repeatAY, repeatBD, repeatBH, repeatBJ, repeatBO, repeatBP, repeatBQ, repeatBT, repeatBU, repeatBW, repeatBY, repeatCI, repeatCJ, repeatCO, repeatCR}
var labels = []string{"Map", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

func basicMap(lines [][]byte, first *[128]uint8) {
	index := make(map[string]uint8, len(lines))
	for i, v := range lines {
		if j, ok := index[string(v)]; ok {
			first[i] = j
			continue
		}
		index[string(v)] = uint8(i)
		first[i] = uint8(i)
	}
}

func exhaustive(lines [][]byte) (out [128]uint8) {
	for i, v := range lines {
		out[i] = uint8(i)
		for j := 0; j < i; j++ {
			if bytes.Equal(v, lines[j]) {
				out[i] = uint8(j)
				break
			}
		}
	}
	return
}

type task struct {
	Label string
	Lines [][]byte
	Order []int
}
type record struct {
	Times  []int64
	Unique int
}

var problems = make(map[string]string)
var tested int

func test(q task) {
	if len(q.Lines) < 1 || len(q.Lines) > 128 {
		panic("bad test size")
	}
	want := exhaustive(q.Lines)
	for j, g := range methods {
		name := labels[j]
		if _, failed := problems[name]; failed {
			continue
		}
		func() {
			defer func() {
				if err := recover(); err != nil {
					problems[name] = fmt.Sprint(q.Label, ": ", err)
				}
			}()
			var got [128]uint8
			copyLines := make([][]byte, len(q.Lines))
			for i, line := range q.Lines {
				copyLines[i] = bytes.Clone(line)
				got[i] = 255
			}
			g(copyLines, &got)
			for i, line := range q.Lines {
				if !bytes.Equal(copyLines[i], line) {
					panic("input mutation")
				}
				if got[i] != want[i] {
					panic(fmt.Sprintf("wrong index %d", i))
				}
			}
		}()
	}
	tested++
}

func generated() {
	rng := rand.New(rand.NewSource(493713))
	for n := 1; n <= 128; n++ {
		for trial := 0; trial < 12; trial++ {
			values := make([][]byte, n)
			for i := range values {
				var v []byte
				switch trial % 6 {
				case 0:
					v = make([]byte, rng.Intn(33))
				case 1:
					v = bytes.Repeat([]byte("A"), 513)
					v[i+134] = byte(i)
				case 2:
					v = make([]byte, n)
				case 3:
					v = make([]byte, rng.Intn(2))
				case 4:
					v = bytes.Repeat([]byte("letter"), 128)
					v[len(v)-1] = byte(i % 47)
				case 5:
					v = make([]byte, 1<<rng.Intn(10))
				}
				if trial%6 != 1 && trial%6 != 4 {
					rng.Read(v)
				}
				if i > 0 && rng.Intn(4) < trial/6+1 {
					v = values[rng.Intn(i)]
				}
				values[i] = v
			}
			test(task{Label: fmt.Sprintf("random/%d/%d", n, trial), Lines: values})
		}
	}
	test(task{Label: "nil", Lines: [][]byte{nil, {}, []byte(""), {0}, nil, {0}}})
}

func sample(q task, allocation bool) record {
	wanted := exhaustive(q.Lines)
	var got [128]uint8
	n := len(q.Lines)
	times := make([]int64, len(q.Order))
	unique := 0
	for i := range q.Lines {
		if wanted[i] == uint8(i) {
			unique++
		}
	}
	for j, k := range q.Order {
		g := methods[k]
		for i := range q.Lines {
			got[i] = 255
		}
		if allocation {
			times[j] = int64(testing.AllocsPerRun(12, func() { g(q.Lines, &got) }))
		} else {
			start := time.Now()
			g(q.Lines, &got)
			times[j] = time.Since(start).Nanoseconds()
		}
		if !bytes.Equal(wanted[:n], got[:n]) {
			panic(q.Label + " " + labels[k])
		}
	}
	return record{times, unique}
}

func main() {
	runtime.GOMAXPROCS(1)
	if len(os.Args) != 2 {
		panic("expected check, time or alloc")
	}
	mode := os.Args[1]
	scan := bufio.NewScanner(os.Stdin)
	scan.Buffer(make([]byte, 65536), 48<<20)
	enc := json.NewEncoder(os.Stdout)
	if err := enc.Encode(labels); err != nil {
		panic(err)
	}
	if mode == "check" {
		generated()
	}
	for scan.Scan() {
		var q task
		if err := json.Unmarshal(scan.Bytes(), &q); err != nil {
			panic(err)
		}
		switch mode {
		case "check":
			test(q)
		case "time", "alloc":
			if err := enc.Encode(sample(q, mode == "alloc")); err != nil {
				panic(err)
			}
		default:
			panic("unknown mode")
		}
	}
	if err := scan.Err(); err != nil {
		panic(err)
	}
	if err := enc.Encode(problems); err != nil {
		panic(err)
	}
	if err := enc.Encode(tested); err != nil {
		panic(err)
	}
}
