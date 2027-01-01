// A timing control. Read exactly one bare numeric request from standard input.
package main

import (
	"fmt"
	"io"
	"os"

	"speedups.local/first/region"
)

func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	reader := region.GridJSON
	switch os.Args[1] {
	case "paired":
		reader = region.PairedJSON
	case "grid":
	default:
		os.Exit(2)
	}
	input, err := io.ReadAll(io.LimitReader(os.Stdin, (32<<20)+1))
	if err != nil || len(input) > 32<<20 {
		os.Exit(2)
	}
	out, err := reader(input)
	if err != nil {
		os.Exit(2)
	}
	if _, err := fmt.Fprintln(os.Stdout, out); err != nil {
		os.Exit(1)
	}
}
