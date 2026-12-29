# Sort drawing annotations by sheet

A drawing archive exports an integer for each annotation. Its last five decimal digits identify the mark. The preceding digits identify the sheet, numbered 1 through 99,999. The compact export uses the unpadded sheet number as ASCII bytes. The browser adds a prefix and pads the number to five places so sorting the headings as bytes puts sheet 9 before sheet 10.

For example, record 4,200,137 denotes mark 137 on sheet 42. Its compact field is `b"42"` and its browser heading is `b"Sheet 00042"`. Another annotation on that sheet needs the same heading. The result contains one heading per record in input order.

## Generating distinct records

The seed supplies a starting sheet and mark. Each of the k sheet choices advances by 1,024 modulo 99,999. The stride is a power of two and the modulus is odd, so no choice repeats before all 99,999 sheets have been visited. Cycling through the first k choices makes the sheet depend only on the seed and the position modulo k. Marks increase by one and never exceed 18,929, so they stay in their five-digit field and keep every record distinct.

## First request

The batch implementation formats the integer sheet number directly with one padded decimal conversion. For fewer than eight items it skips grouping. Otherwise it extracts the numbers and builds a dictionary keyed by sheet. When all differ, it formats the numbers in order. When sheets recur, it formats each distinct heading once and looks up the results in the original sequence.

The dictionary and number tuple take extra space proportional to the distinct sheets and total records respectively. With few repeats, grouping can cost more than the conversions it saves. No lookup survives the request.
