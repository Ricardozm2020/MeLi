mod core;

use tauri::RunEvent;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .setup(|_| {
            if let Err(err) = core::ensure_core() {
                eprintln!("{err}");
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|_, event| {
        if let RunEvent::Exit = event {
            // The independently running service knows whether this window owns it.
            if let Err(err) = core::detach() {
                eprintln!("could not detach from the personal core: {err}");
            }
        }
    });
}
