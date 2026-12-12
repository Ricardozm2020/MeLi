//! Start the independent personal core. The Python service owns its data directory.
use std::net::{SocketAddr, TcpStream};
use std::path::PathBuf;
use std::io::{Read, Write};
use std::process::Command;
use std::time::Duration;

pub const CORE_ADDR: &str = "127.0.0.1:8766";

pub fn core_is_running() -> bool {
    let addr: SocketAddr = CORE_ADDR.parse().expect("valid address");
    TcpStream::connect_timeout(&addr, Duration::from_millis(300)).is_ok()
}

/// The command that starts the core.
///
/// `MELI_PERSONAL_CORE_CMD` overrides it. Debug builds run the checked-out core with
/// uv. Release builds run the bundled `meli-core` sidecar that sits next to
/// the app's executable (see `scripts/build-core-sidecar.sh`), falling back
/// to `meli` on PATH.
fn core_command() -> Command {
    if let Ok(cmd) = std::env::var("MELI_PERSONAL_CORE_CMD") {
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

/// Reuse an existing core across window lifetimes.
pub fn ensure_core() -> Result<(), String> {
    if core_is_running() {
        return Ok(());
    }
    let mut child = core_command()
        .arg("--desktop")
        .spawn()
        .map_err(|e| format!("could not start the MeLi core: {e}"))?;
    std::thread::spawn(move || {
        let _ = child.wait();
    });
    Ok(())
}

pub fn detach() -> std::io::Result<()> {
    let mut client = TcpStream::connect(CORE_ADDR)?;
    client.set_read_timeout(Some(Duration::from_secs(2)))?;
    client.write_all(b"POST /desktop/exit HTTP/1.1\r\nHost: 127.0.0.1:8766\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")?;
    let mut reply = String::new();
    client.read_to_string(&mut reply)?;
    if !reply.starts_with("HTTP/1.1 200 ") {
        return Err(std::io::Error::other("desktop detach failed"));
    }
    Ok(())
}
