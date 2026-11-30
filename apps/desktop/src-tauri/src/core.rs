//! Launching the local Python core and handing it the data key.
//!
//! The data key that encrypts memories and the audit log lives in the OS
//! keychain, never on disk next to the database. The desktop app reads it
//! (creating it on first run) and passes it to the core through the
//! `MELI_DATA_KEY` environment variable.

use base64::{engine::general_purpose::STANDARD, Engine};
use std::net::{SocketAddr, TcpStream};
use std::path::PathBuf;
use std::process::{Child, Command};
use std::time::Duration;

pub const CORE_ADDR: &str = "127.0.0.1:8765";
const KEYCHAIN_SERVICE: &str = "dev.meli.desktop";
const KEYCHAIN_USER: &str = "data-key";

/// Return the base64 data key from the keychain, creating it on first run.
pub fn data_key() -> Result<String, String> {
    let entry = keyring::Entry::new(KEYCHAIN_SERVICE, KEYCHAIN_USER).map_err(|e| e.to_string())?;
    match entry.get_password() {
        Ok(key) => Ok(key),
        Err(keyring::Error::NoEntry) => {
            let mut raw = [0u8; 32];
            getrandom::getrandom(&mut raw).map_err(|e| e.to_string())?;
            let key = STANDARD.encode(raw);
            entry.set_password(&key).map_err(|e| e.to_string())?;
            Ok(key)
        }
        Err(e) => Err(e.to_string()),
    }
}

pub fn core_is_running() -> bool {
    let addr: SocketAddr = CORE_ADDR.parse().expect("valid address");
    TcpStream::connect_timeout(&addr, Duration::from_millis(300)).is_ok()
}

/// The command that starts the core.
///
/// `MELI_CORE_CMD` overrides it. Debug builds run the checked-out core with
/// uv. Release builds run the bundled `meli-core` sidecar that sits next to
/// the app's executable (see `scripts/build-core-sidecar.sh`), falling back
/// to `meli` on PATH.
fn core_command() -> Command {
    if let Ok(cmd) = std::env::var("MELI_CORE_CMD") {
        let mut parts = cmd.split_whitespace();
        let mut c = Command::new(parts.next().unwrap_or("meli"));
        c.args(parts);
        return c;
    }
    if cfg!(debug_assertions) {
        let core_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../../core");
        let mut c = Command::new("uv");
        c.arg("run").arg("--project").arg(core_dir).arg("meli");
        return c;
    }
    let sidecar = std::env::current_exe().ok().and_then(|exe| {
        exe.parent()
            .map(|dir| dir.join(format!("meli-core{}", std::env::consts::EXE_SUFFIX)))
    });
    match sidecar {
        Some(path) if path.exists() => Command::new(path),
        _ => Command::new("meli"),
    }
}

/// Start the core unless one is already listening. Returns the child we own.
pub fn ensure_core() -> Result<Option<Child>, String> {
    if core_is_running() {
        return Ok(None);
    }
    let mut cmd = core_command();
    match data_key() {
        Ok(key) => {
            cmd.env("MELI_DATA_KEY", key);
        }
        // No usable keychain (e.g. Linux without a Secret Service). The core
        // then keeps its key in a file only the current user can read.
        Err(err) => eprintln!("OS keychain unavailable, using the core's key file: {err}"),
    }
    let child = cmd
        .spawn()
        .map_err(|e| format!("could not start the MeLi core: {e}"))?;
    Ok(Some(child))
}
