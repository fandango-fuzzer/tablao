//! Rust implementations of JSON for the differential harness, behind the driver line protocol
//! (harness/differential/core.py):
//!
//!     rsdata <implementation> <file>...
//!
//! prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
//! `crash` when the decoder panicked (caught per input with catch_unwind). The JSON shape is
//! that of drivers/json.h. This crate is separate from drivers/rust so that its dependencies
//! are pinned on their own.
use serde_json::{json, Value};
use std::io::Write;

type Decoded = Result<Value, String>;

/// sonic-rs: its own SIMD parser into `sonic_rs::Value`. Objects keep their members in order
/// with duplicates; integers are i64 or u64, other numbers f64, printed in the shortest form
/// that reads back to the same double.
fn sonic_tree(value: &sonic_rs::Value) -> Value {
    use sonic_rs::{JsonContainerTrait, JsonType, JsonValueTrait};
    match value.get_type() {
        JsonType::Null => json!({"null": true}),
        JsonType::Boolean => json!({"bool": value.as_bool().unwrap_or(false)}),
        JsonType::Number => {
            let text = if let Some(i) = value.as_i64() {
                i.to_string()
            } else if let Some(u) = value.as_u64() {
                u.to_string()
            } else {
                format!("{:e}", value.as_f64().unwrap_or(f64::NAN))
            };
            json!({"number": text})
        }
        JsonType::String => json!({"string": hex::encode(value.as_str().unwrap_or("").as_bytes())}),
        JsonType::Array => json!({"array": value.as_array().map(|items| items.iter()
            .map(sonic_tree).collect::<Vec<_>>()).unwrap_or_default()}),
        JsonType::Object => json!({"object": value.as_object().map(|members| members.iter()
            .map(|(k, v)| json!([hex::encode(k.as_bytes()), sonic_tree(v)]))
            .collect::<Vec<_>>()).unwrap_or_default()}),
    }
}

fn sonic(data: &[u8]) -> Decoded {
    let value: sonic_rs::Value = sonic_rs::from_slice(data).map_err(|e| e.to_string())?;
    Ok(sonic_tree(&value))
}

fn decoder(name: &str) -> Option<fn(&[u8]) -> Decoded> {
    Some(match name {
        "sonic-rs" => sonic,
        _ => return None,
    })
}

fn clean(text: &str) -> String {
    text.replace(['\t', '\n'], " ").chars().take(300).collect()
}

/// A fatal signal must not raise a macOS crash report: the handler writes the marker of
/// drivers/crash.h and exits with 128 + N (as in drivers/rust).
extern "C" fn fatal_signal(signum: libc::c_int) {
    let mut message = *b"diff-driver: fatal signal 00\n";
    let n = message.len();
    message[n - 3] = b'0' + (signum / 10 % 10) as u8;
    message[n - 2] = b'0' + (signum % 10) as u8;
    unsafe {
        libc::write(2, message.as_ptr().cast(), n);
        libc::_exit(128 + signum);
    }
}

fn install_crash_handlers() {
    for signum in [libc::SIGSEGV, libc::SIGBUS, libc::SIGABRT, libc::SIGFPE, libc::SIGILL] {
        unsafe {
            let mut action: libc::sigaction = std::mem::zeroed();
            action.sa_sigaction = fatal_signal as extern "C" fn(libc::c_int) as usize;
            action.sa_flags = libc::SA_ONSTACK;
            libc::sigemptyset(&mut action.sa_mask);
            libc::sigaction(signum, &action, std::ptr::null_mut());
        }
    }
}

fn main() {
    install_crash_handlers();
    let args: Vec<String> = std::env::args().collect();
    let decode = decoder(&args[1]).unwrap_or_else(|| {
        eprintln!("unknown implementation {}", args[1]);
        std::process::exit(2)
    });
    std::panic::set_hook(Box::new(|_| {}));
    let stdout = std::io::stdout();
    for (index, path) in args[2..].iter().enumerate() {
        let line = match std::fs::read(path) {
            Err(_) => format!("{index}\treject\tcannot read file"),
            Ok(data) => match std::panic::catch_unwind(|| decode(&data)) {
                Ok(Ok(value)) => format!("{index}\tok\t{value}"),
                Ok(Err(message)) => format!("{index}\treject\t{}", clean(&message)),
                Err(panic) => {
                    let message = panic
                        .downcast_ref::<String>()
                        .cloned()
                        .or_else(|| panic.downcast_ref::<&str>().map(|s| s.to_string()))
                        .unwrap_or_default();
                    format!("{index}\tcrash\trust panic: {}", clean(&message))
                }
            },
        };
        let mut out = stdout.lock();
        writeln!(out, "{line}").ok();
        out.flush().ok();
    }
}
