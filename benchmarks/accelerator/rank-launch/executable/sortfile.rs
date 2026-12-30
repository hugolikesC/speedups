//! Stable ordering of original LF-terminated records by integer and folded label.
#![forbid(unsafe_code)]

use std::env;
use std::fs;
use std::io::{self, BufWriter, Write};
use std::ops::Range;
use std::str::Chars;

mod folding {
    include!("fold.rs");
}

fn invalid() -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, "invalid ranking record")
}

fn hex4(chars: &mut Chars<'_>) -> io::Result<u32> {
    let mut value = 0;
    for _ in 0..4 {
        let digit = chars
            .next()
            .and_then(|c| c.to_digit(16))
            .ok_or_else(invalid)?;
        value = value * 16 + digit;
    }
    Ok(value)
}

// The opening backslash has already been consumed.
fn escape(chars: &mut Chars<'_>) -> io::Result<char> {
    match chars.next().ok_or_else(invalid)? {
        c @ ('"' | '\\' | '/') => Ok(c),
        'b' => Ok('\x08'),
        'f' => Ok('\x0c'),
        'n' => Ok('\n'),
        'r' => Ok('\r'),
        't' => Ok('\t'),
        'u' => {
            let mut x = hex4(chars)?;
            if (0xd800..=0xdbff).contains(&x) {
                if chars.next() != Some('\\') || chars.next() != Some('u') {
                    return Err(invalid());
                }
                let low = hex4(chars)?;
                if !(0xdc00..=0xdfff).contains(&low) {
                    return Err(invalid());
                }
                x = 0x10000 + ((x - 0xd800) << 10) + (low - 0xdc00);
            }
            char::from_u32(x).ok_or_else(invalid)
        }
        _ => Err(invalid()),
    }
}

// Validate without allocating. The returned view retains all original escapes.
fn quoted(text: &str) -> io::Result<(&str, &str)> {
    let body = text.strip_prefix('"').ok_or_else(invalid)?;
    let mut chars = body.chars();
    while let Some(c) = chars.next() {
        match c {
            '"' => {
                let rest = chars.as_str();
                return Ok((&body[..body.len() - rest.len() - 1], rest));
            }
            '\\' => {
                escape(&mut chars)?;
            }
            '\0'..='\x1f' => return Err(invalid()),
            _ => {}
        }
    }
    Err(invalid())
}

fn fold_into(raw: &str, dst: &mut Vec<u8>) -> io::Result<()> {
    let mut chars = raw.chars();
    while let Some(c) = chars.next() {
        let c = if c == '\\' { escape(&mut chars)? } else { c };
        if c.is_ascii() {
            dst.push(c.to_ascii_lowercase() as u8);
            continue;
        }
        let i = c as usize;
        let page = folding::PAGES[i >> 8] as usize;
        let code = folding::ENTRIES[page][i & 255] as usize;
        if code == 0 {
            dst.extend_from_slice(c.encode_utf8(&mut [0; 4]).as_bytes());
        } else {
            let (start, len) = (code >> 8, code & 255);
            dst.extend_from_slice(&folding::DATA[start..start + len]);
        }
    }
    Ok(())
}

struct Row<'a> {
    line: &'a [u8],
    label: &'a str,
}

fn parse(line: &str) -> io::Result<(i64, Row<'_>)> {
    let record = line.strip_suffix('\n').ok_or_else(invalid)?;
    let (number, fields) = record.split_once('\t').ok_or_else(invalid)?;
    if number.starts_with('+')
        || number.starts_with("-0")
        || (number.starts_with('0') && number.len() > 1)
    {
        return Err(invalid());
    }
    let value = number.parse::<i64>().map_err(|_| invalid())?;
    let (label, rest) = quoted(fields.strip_prefix('[').ok_or_else(invalid)?)?;
    let (_, rest) = quoted(rest.strip_prefix(',').ok_or_else(invalid)?)?;
    let id = rest.strip_prefix("]\t").ok_or_else(invalid)?;
    if !(1..=40).contains(&id.len()) || !id.bytes().all(|b| (32..=126).contains(&b)) {
        return Err(invalid());
    }
    Ok((
        value,
        Row {
            line: line.as_bytes(),
            label,
        },
    ))
}

#[derive(Clone, Copy)]
struct Rank {
    value: i64,
    index: usize,
}

struct Key {
    rank: Rank,
    label: Range<usize>,
}

// Both algorithms use the same decoder and reusable byte storage. UTF-8 byte
// order agrees with code-point order for Unicode scalar strings. Original row
// position breaks every remaining tie, even after an unstable partition.
#[derive(Default)]
struct Buffer {
    bytes: Vec<u8>,
    keys: Vec<Key>,
}

impl Buffer {
    fn refine(&mut self, rows: &[Row], ranks: &mut [Rank], take: usize) -> io::Result<()> {
        let Self { bytes, keys } = self;
        bytes.clear();
        keys.clear();
        for &rank in ranks.iter() {
            let start = bytes.len();
            fold_into(rows[rank.index].label, bytes)?;
            keys.push(Key {
                rank,
                label: start..bytes.len(),
            });
        }
        let cmp = |a: &Key, b: &Key| {
            a.rank
                .value
                .cmp(&b.rank.value)
                .then_with(|| bytes[a.label.clone()].cmp(&bytes[b.label.clone()]))
                .then_with(|| a.rank.index.cmp(&b.rank.index))
        };
        if take > 0 && take < keys.len() {
            keys.select_nth_unstable_by(take - 1, cmp);
        }
        keys[..take].sort_unstable_by(cmp);
        for (dst, src) in ranks.iter_mut().zip(&keys[..take]) {
            *dst = src.rank;
        }
        Ok(())
    }
}

fn rank(text: &str, limit: usize, eager: bool, out: &mut impl Write) -> io::Result<()> {
    let mut rows = Vec::new();
    let mut order = Vec::new();
    for line in text.split_inclusive('\n') {
        let (value, row) = parse(line)?;
        order.push(Rank {
            value,
            index: rows.len(),
        });
        rows.push(row);
    }
    let n = order.len();
    let k = n.min(limit);
    let mut buf = Buffer::default();
    if eager {
        buf.refine(&rows, &mut order, n)?;
    } else if k > 0 {
        if k < n {
            let (_, boundary, _) = order.select_nth_unstable_by_key(k - 1, |r| r.value);
            let threshold = boundary.value;
            // The cutoff can split a primary tie. Keep that entire group.
            order.retain(|r| r.value <= threshold);
        }
        order.sort_unstable_by_key(|r| r.value);
        let mut start = 0;
        while start < k {
            let mut end = start + 1;
            while end < order.len() && order[end].value == order[start].value {
                end += 1;
            }
            if end > start + 1 {
                buf.refine(&rows, &mut order[start..end], end.min(k) - start)?;
            }
            start = end;
        }
    }
    for item in &order[..k] {
        out.write_all(rows[item.index].line)?;
    }
    out.flush()
}

fn usage() -> io::Error {
    io::Error::new(
        io::ErrorKind::InvalidInput,
        "usage: sortfile [--eager] LIMIT|all INPUTFILE",
    )
}

fn main() -> io::Result<()> {
    let mut args = env::args_os().skip(1);
    let mut count = args.next().ok_or_else(usage)?;
    let eager = count == "--eager";
    if eager {
        count = args.next().ok_or_else(usage)?;
    }
    let file = args.next().ok_or_else(usage)?;
    if args.next().is_some() {
        return Err(usage());
    }
    let limit = match count.to_str() {
        Some("all") => usize::MAX,
        Some(s) if !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()) => {
            s.bytes().fold(0usize, |n, b| {
                n.saturating_mul(10).saturating_add((b - b'0') as usize)
            })
        }
        _ => return Err(usage()),
    };
    let input = fs::read_to_string(file)?;
    let mut out = BufWriter::with_capacity(128 * 1024, io::stdout().lock());
    rank(&input, limit, eager, &mut out)
}
