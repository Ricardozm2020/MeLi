// The Rust layer is where local-only concerns live: launching the Python core,
// OS keychain access, and (later) end-to-end encryption for messaging.

mod core;

use std::process::Child;
use std::sync::Mutex;
use tauri::{Manager, RunEvent};

struct CoreProcess(Mutex<Option<Child>>);

#[tauri::command]
fn app_version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

#[tauri::command]
fn core_running() -> bool {
    core::core_is_running()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![app_version, core_running])
        .setup(|app| {
            let child = match core::ensure_core() {
                Ok(child) => child,
                Err(err) => {
                    // The UI shows "core not running" and falls back to sample data.
                    eprintln!("{err}");
                    None
                }
            };
            app.manage(CoreProcess(Mutex::new(child)));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|handle, event| {
        if let RunEvent::Exit = event {
            // Stop the core we started; leave one the user started alone.
            if let Some(state) = handle.try_state::<CoreProcess>() {
                if let Some(mut child) = state.0.lock().unwrap().take() {
                    let _ = child.kill();
                }
            }
        }
    });
}
