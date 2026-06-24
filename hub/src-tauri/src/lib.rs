mod hub;

use hub::{
    close_overlay, configure_windows, get_hub_context, install_plugin, launch_overlay_if_requested,
    launch_plugin_gui, list_installed_plugins, register_plugin_context_menu, run_plugin_from_path,
    uninstall_plugin, unregister_plugin_context_menu, AppState,
};

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let state = AppState::new();

    tauri::Builder::default()
        .plugin(tauri_plugin_notification::init())
        .manage(state)
        .setup(|app| {
            configure_windows(app)
                .map_err(|error| -> Box<dyn std::error::Error> { error.into() })?;
            launch_overlay_if_requested(app.handle().clone());
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            get_hub_context,
            list_installed_plugins,
            install_plugin,
            uninstall_plugin,
            register_plugin_context_menu,
            unregister_plugin_context_menu,
            launch_plugin_gui,
            run_plugin_from_path,
            close_overlay,
        ])
        .run(tauri::generate_context!())
        .expect("error while running Knife Hub");
}
