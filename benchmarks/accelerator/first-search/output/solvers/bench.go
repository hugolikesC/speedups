// Measure the complete JSON byte slice. No search or file operations are timed.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"math/bits"
	"math/rand/v2"
	"os"
	"runtime"
	"slices"
	"strconv"
	"time"
)

type encoder func([]byte, []uint64) []byte

var methods = []encoder{nil, standard, appendD, appendG, appendR, appendV, appendAA, appendAE, appendAM, appendAN, appendAS, appendAY, appendBD, appendBH, appendBJ, appendBO, appendBP, appendBQ, appendBT, appendBU, appendBW, appendBY, appendCI, appendCJ, appendCO, appendCR}
var labels = []string{"JSON", "Standard", "D", "G", "R", "V", "AA", "AE", "AM", "AN", "AS", "AY", "BD", "BH", "BJ", "BO", "BP", "BQ", "BT", "BU", "BW", "BY", "CI", "CJ", "CO", "CR"}

type input struct {
	Label  string
	Stride int
	Data   []uint64
	Want   []byte
	Order  []int
}

func standard(dst []byte, row []uint64) []byte {
	dst = append(dst, '[')
	first := true
	for i, word := range row {
		for word != 0 {
			if !first {
				dst = append(dst, ',')
			}
			first = false
			dst = strconv.AppendUint(dst, uint64(i*64+1+bits.TrailingZeros64(word)), 10)
			word &= word - 1
		}
	}
	return append(dst, ']')
}

func numbers(row []uint64) []int {
	out := []int{}
	for i, v := range row {
		for v != 0 {
			out = append(out, i*64+1+bits.TrailingZeros64(v))
			v &= v - 1
		}
	}
	return out
}

func result(q *input, fn encoder) []byte {
	if fn == nil {
		rows := make([][]int, len(q.Data)/q.Stride)
		for i := range rows {
			rows[i] = numbers(q.Data[i*q.Stride : (i+1)*q.Stride])
		}
		var b bytes.Buffer
		if err := json.NewEncoder(&b).Encode(rows); err != nil {
			panic(err)
		}
		return b.Bytes()
	}
	dst := make([]byte, 1, 2048)
	dst[0] = '['
	for i := 0; i < len(q.Data); i += q.Stride {
		if i > 0 {
			dst = append(dst, ',')
		}
		dst = fn(dst, q.Data[i:i+q.Stride])
	}
	return append(dst, ']', '\n')
}

func validate(fn encoder) (why string) {
	defer func() {
		if recover() != nil {
			why = "panic in row check"
		}
	}()
	generator := rand.New(rand.NewPCG(148832, 19366))
	for i := 0; i < 4096; i++ {
		n := 1 + i%64
		row := make([]uint64, n)
		for j := range row {
			v := generator.Uint64()
			switch (i / 64) % 8 {
			case 0:
				v = 0
			case 1:
				v = ^uint64(0)
			case 2:
				v = 1 << uint(i%64)
			case 3:
				v = (uint64(1) << 63) | 1
			case 4:
				v = v & generator.Uint64() & generator.Uint64()
			case 5:
				v = v | generator.Uint64()
			}
			row[j] = v
		}
		original := slices.Clone(row)
		ref, err := json.Marshal(numbers(row))
		if err != nil {
			panic(err)
		}
		for _, space := range []int{-1, 0, 65536} {
			var b []byte
			want := ref
			if space >= 0 {
				b = make([]byte, 3, space+3)
				copy(b, "abc")
				want = append([]byte("abc"), ref...)
			}
			got := fn(b, row)
			if !bytes.Equal(want, got) || !slices.Equal(row, original) {
				return fmt.Sprintf("row %d capacity %d", i, space)
			}
		}
	}
	return ""
}

func correct(q *input, fn encoder) (why string) {
	defer func() {
		if recover() != nil {
			why = "panic"
		}
	}()
	data := slices.Clone(q.Data)
	copyQ := *q
	copyQ.Data = data
	got := result(&copyQ, fn)
	if !bytes.Equal(got, q.Want) || !slices.Equal(data, q.Data) {
		return "answer or mutation"
	}
	return ""
}

func main() {
	if len(os.Args) != 2 || os.Args[1] != "check" && os.Args[1] != "time" {
		panic("check or time")
	}
	runtime.GOMAXPROCS(1)
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 64<<10), 64<<20)
	enc := json.NewEncoder(os.Stdout)
	emit := func(v any) {
		if err := enc.Encode(v); err != nil {
			panic(err)
		}
	}
	emit(labels)
	errors := map[string]string{}
	count := 0
	if os.Args[1] == "check" {
		for j, fn := range methods[1:] {
			if why := validate(fn); why != "" {
				errors[labels[j+1]] = why
			}
		}
	}
	for scanner.Scan() {
		var q input
		if err := json.Unmarshal(scanner.Bytes(), &q); err != nil {
			panic(err)
		}
		if q.Stride < 1 || q.Stride > 64 || len(q.Data)%q.Stride != 0 {
			panic("shape")
		}
		if os.Args[1] == "check" {
			for j, fn := range methods {
				if errors[labels[j]] != "" {
					continue
				}
				if why := correct(&q, fn); why != "" {
					errors[labels[j]] = q.Label + " " + why
				}
			}
		} else {
			times := make([]int64, len(q.Order))
			for i, k := range q.Order {
				fn := methods[k]
				start := time.Now()
				got := result(&q, fn)
				times[i] = time.Since(start).Nanoseconds()
				if !bytes.Equal(got, q.Want) || times[i] <= 0 {
					panic(q.Label + " " + labels[k])
				}
			}
			emit(times)
		}
		count++
	}
	if scanner.Err() != nil {
		panic(scanner.Err())
	}
	if os.Args[1] == "check" {
		emit(errors)
	}
	emit(count)
}
