//! A single per-call CPython extension for range loops, byte scans and state rules.
//! No Python headers or CPython object layouts are used on the Rust side.
#![deny(unsafe_op_in_unsafe_fn)]

#[path = "../first-process/native/hybrid/interpreter.rs"]
mod interpreter;
mod reader {
    #![allow(dead_code)]
    include!("../first-process/native/reader.rs");
    include!("../first-process/native/hybrid/binding/ordinary/command/lower.rs");
    include!("../bytes/scan.rs");
}
mod emitter {
    #![allow(dead_code, unused_imports)]
    include!(env!("BYTE_EMITTER"));
    include!("../bytes/jit.rs");
}
#[path = "../bytes/tables.rs"]
mod tables;
include!(env!("BYTE_CALCULATE"));

use std::ffi::c_void;
use std::panic::catch_unwind;
type Values = [i64; 24];

extern "C" {
    fn firststep_module_init() -> *mut c_void;
}

// The Python loader calls this with the GIL held. A Rust export keeps the
// module entry visible when the C translation unit is linked into a cdylib.
#[allow(non_snake_case)]
#[no_mangle]
pub extern "C" fn PyInit_firststep() -> *mut c_void {
    // SAFETY: the linked C initializer uses the standard no-argument ABI.
    unsafe { firststep_module_init() }
}

fn record(result: &mut Values, values: &[i64], tuple: bool) -> Option<()> {
    if !(1..=16).contains(&values.len()) || (!tuple && values.len() != 1) {
        return None;
    }
    result[0] = values.len() as i64;
    result[1] = i64::from(tuple);
    result[2..2 + values.len()].copy_from_slice(values);
    Some(())
}

// Reuse the two existing readers including their exact tuple and scalar
// formatting. Parse at most 16 decimal fields, never Python syntax.
fn packed(result: &mut Values, text: &str) -> Option<()> {
    if let Some(inner) = text.strip_prefix('(').and_then(|x| x.strip_suffix(')')) {
        let s = inner.strip_suffix(',').unwrap_or(inner);
        let values = s
            .split(", ")
            .map(|x| x.parse::<i64>().ok())
            .collect::<Option<Vec<_>>>()?;
        record(result, &values, true)
    } else {
        record(result, &[text.parse::<i64>().ok()?], false)
    }
}

fn work(result: &mut Values, w: stepfast::Work) {
    result[19..].copy_from_slice(&[
        w.concrete as i64,
        w.polynomial as i64,
        w.cycle as i64,
        w.native as i64,
        w.proofs as i64,
    ]);
}

fn evaluate(mode: u32, source: &[u8], name: &[u8], args: &[i64], data: &[u8]) -> Option<Values> {
    if source.iter().any(|&b| !matches!(b, 9 | 10 | 13 | 32..=126)) || !name.is_ascii() {
        return None;
    }
    let function = std::str::from_utf8(name).ok()?;
    let mut out = [0; 24];
    match mode {
        0 => {
            let r = reader::solve(source, function, args).ok()?;
            packed(&mut out, &r.value)?;
            out[18] = 1;
            work(&mut out, r.work);
        }
        1 => {
            let scan = reader::scan(source, function, args[0]).ok()?;
            let (state, method) = calculate(&scan, data, false).ok()?;
            packed(&mut out, &scan.result(&state).ok()?)?;
            let n = data.len() as i64;
            match method.as_str() {
                "direct" => {
                    out[18] = 2;
                    out[19] = n;
                }
                "native" => {
                    out[18] = 3;
                    out[22] = n;
                }
                _ => {
                    let (tag, count) = method.split_once('-')?;
                    let prefix = match tag {
                        "table" => 10,
                        "sparse" => 20,
                        _ => return None,
                    };
                    let size = count.parse::<i64>().ok()?;
                    if !(1..=8).contains(&size) {
                        return None;
                    }
                    out[18] = prefix + size;
                    out[20] = n;
                }
            }
        }
        2 => {
            let r = stepfast::run(source, args[0], args[1]).ok()?;
            record(&mut out, &r.state, true)?;
            work(&mut out, r.work);
        }
        _ => return None,
    }
    Some(out)
}

/// # Safety
/// Nonempty input slices must be initialized, aligned and readable for the
/// indicated lengths until this function returns. The output must point to
/// 24 disjoint writable aligned i64 slots. No pointer is ever retained.
#[no_mangle]
pub unsafe extern "C" fn firststep_v1(
    mode: u32,
    source: *const u8,
    nsource: usize,
    name: *const u8,
    nname: usize,
    args: *const i64,
    nargs: usize,
    data: *const u8,
    ndata: usize,
    out: *mut i64,
) -> i32 {
    if source.is_null()
        || out.is_null()
        || !(1..=131072).contains(&nsource)
        || nname > 128
        || nargs > 16
        || ndata > 100_000_000
        || (nname != 0 && name.is_null())
        || (nargs != 0 && args.is_null())
        || (ndata != 0 && data.is_null())
        || !matches!(
            (mode, nname, nargs, ndata),
            (0, 1..=128, _, 0) | (1, 1..=128, 1, _) | (2, 0, 2, 0)
        )
    {
        return 1;
    }
    // SAFETY: lengths and null pointers were checked above. The C wrapper
    // retains the Python byte objects and arguments under the GIL. Empty
    // inputs use Rust's static empty slice, never from_raw_parts(NULL, 0).
    let (source, name, args, data) = unsafe {
        (
            std::slice::from_raw_parts(source, nsource),
            if nname == 0 {
                &[][..]
            } else {
                std::slice::from_raw_parts(name, nname)
            },
            if nargs == 0 {
                &[][..]
            } else {
                std::slice::from_raw_parts(args, nargs)
            },
            if ndata == 0 {
                &[][..]
            } else {
                std::slice::from_raw_parts(data, ndata)
            },
        )
    };
    match catch_unwind(|| evaluate(mode, source, name, args, data)) {
        Ok(Some(values)) => {
            // SAFETY: the fixed C output buffer has space for 24 words.
            unsafe {
                std::ptr::copy_nonoverlapping(values.as_ptr(), out, values.len());
            }
            0
        }
        Ok(None) => 2,
        Err(_) => 3,
    }
}
