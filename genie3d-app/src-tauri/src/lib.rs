use tauri::{Emitter, Manager};

pub mod backend_manager;
pub mod lifecycle_trace;
pub mod desktop_popup;
mod model_menu;
#[cfg(windows)]
mod model_menu_material;
pub mod mesh_ops;
pub mod native_dialogs;
pub mod slicer_manager;
pub mod window_manager;
pub mod hardware_monitor;
pub mod genie_link;
pub mod companion_direct;
pub mod companion_network;
pub mod companion_identity;
mod frontend_startup;
mod native_clipboard;
#[cfg(target_os = "windows")]
mod renderer_recovery;
mod fbx_export;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    #[cfg(target_os = "windows")]
    {
        let current_args = std::env::var("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS").unwrap_or_default();
        if !current_args.contains("--force-color-profile=srgb") {
            let combined = if current_args.is_empty() {
                "--force-color-profile=srgb".to_string()
            } else {
                format!("{} --force-color-profile=srgb", current_args)
            };
            std::env::set_var("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", combined);
        }
    }
    lifecycle_trace::record("process-entry");
    let context = tauri::generate_context!();
    if !frontend_startup::ensure_frontend(tauri::is_dev(), context.config().build.dev_url.as_ref()) {
        return;
    }
    let backend_manager = backend_manager::BackendManager::new();
    let shutdown_manager = backend_manager.clone();
    let window_shutdown_manager = backend_manager.clone();
    let hardware_monitor = hardware_monitor::HardwareMonitorState::new();
    let hardware_stats_arc = hardware_monitor.stats_arc();

    tauri::Builder::default()
        .plugin(
            tauri_plugin_snap_layout::init()
                .button_id("titlebar-maximize-btn")
                .build(),
        )
        .manage(backend_manager.clone())
        .manage(desktop_popup::TooltipState::default())
        .manage(model_menu::MenuState::default())
        .manage(window_manager::ProjectDirtyState::default())
        .manage(window_manager::RendererRecoveryState::default())
        .manage(hardware_monitor)
        .manage(genie_link::GenieLinkState::default())
        .manage(companion_direct::DirectState::default())
        .on_page_load(|webview,payload| {
            if matches!(payload.event(),tauri::webview::PageLoadEvent::Started) {
                model_menu::owner_navigation(webview.app_handle(),webview.label());
            }
        })
        .on_window_event(move |window, event| {
            model_menu::owner_event(window,event);
            if window.label() == "main" {
                if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                    api.prevent_close();
                    if window_shutdown_manager.is_shutting_down() {
                        return;
                    }
                    #[cfg(target_os = "windows")]
                    if renderer_recovery::request_close(window.app_handle()) { return; }
                    if let Some(dirty_state) = window.try_state::<window_manager::ProjectDirtyState>() {
                        if dirty_state.0.load(std::sync::atomic::Ordering::Relaxed) {
                            window_manager::activate_window(window);
                        }
                    } else {
                        window_manager::activate_window(window);
                    }
                    let _ = window.emit("window-close-requested", ());
                }
            }
        })
        .setup(move |app| {
            if cfg!(debug_assertions) || std::env::var_os("GENIE_LIFECYCLE_TRACE").is_some() {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }
            lifecycle_trace::record("tauri-setup-window-created");
            #[cfg(target_os = "windows")]
            {
                if let Some(main_window) = app.get_webview_window("main") {
                    if let Err(error) = renderer_recovery::attach(&main_window) {
                        log::error!("Could not attach native editor recovery: {error}");
                    }
                    if let Ok(hwnd_obj) = main_window.hwnd() {
                        let hwnd = hwnd_obj.0 as windows_sys::Win32::Foundation::HWND;
                        unsafe {
                            let dark_mode: i32 = 1;
                            windows_sys::Win32::Graphics::Dwm::DwmSetWindowAttribute(
                                hwnd,
                                windows_sys::Win32::Graphics::Dwm::DWMWA_USE_IMMERSIVE_DARK_MODE as u32,
                                &dark_mode as *const _ as *const _,
                                std::mem::size_of::<i32>() as u32,
                            );
                        }
                    }
                    let _ = window_vibrancy::clear_blur(&main_window);
                    let _ = window_vibrancy::apply_acrylic(&main_window, None);


                }
            }
            backend_manager.start(app.handle().clone());
            hardware_monitor::start_monitoring(app.handle().clone(), hardware_stats_arc);
            let handle = app.handle().clone();
            std::thread::spawn(move || {
                std::thread::sleep(std::time::Duration::from_millis(1500));
                if handle.state::<backend_manager::BackendManager>().is_shutting_down() { return; }
                let _ = desktop_popup::get_or_create_popup(&handle, "tooltip");
            });
            Ok(())
        })
        .manage(mesh_ops::AppState {
            mesh: std::sync::Mutex::new(None),
        })
        .invoke_handler(tauri::generate_handler![
            native_clipboard::read_native_clipboard,
            fbx_export::export_fbx,
            lifecycle_trace::frontend_milestone,
            backend_manager::exit_app,
            window_manager::set_project_dirty,
            window_manager::restore_and_focus_window,
            hardware_monitor::get_hardware_stats,
            mesh_ops::init_mesh,
            mesh_ops::set_indices,
            mesh_ops::erase,
            mesh_ops::save_mesh,
            backend_manager::backend_status,
            slicer_manager::detect_slicers,
            slicer_manager::browse_slicer,
            slicer_manager::launch_slicer,
            slicer_manager::open_in_explorer,
            native_dialogs::get_default_paths,
            native_dialogs::pick_folder,
            native_dialogs::pick_save_path,
            native_dialogs::check_file_exists,
            native_dialogs::check_project_collision,
            native_dialogs::atomic_write_file,
            model_menu::model_menu_begin,
            model_menu::model_menu_end,
            model_menu::model_menu_present,
            model_menu::model_menu_hide,
            model_menu::model_menu_ready,
            model_menu::model_menu_painted,
            model_menu::model_menu_action,
            model_menu::model_menu_focus,
            model_menu::model_menu_focus_owner,
            desktop_popup::desktop_tooltip_text,
            desktop_popup::show_desktop_submenu,
            desktop_popup::hide_desktop_submenu,
            genie_link::genie_link_start,
            genie_link::genie_link_resume,
            genie_link::genie_link_stop,
            genie_link::genie_link_claim_image,
            companion_direct::companion_direct_start,
            companion_direct::companion_direct_stop,
            companion_direct::companion_direct_reply,
            genie_link::genie_link_remote_load,
            genie_link::genie_link_remote_save,
            genie_link::genie_link_remote_qr,
            genie_link::genie_link_remote_validate,
            genie_link::genie_link_remote_receive
        ])
        .build(context)
        .expect("error while building tauri application")
        .run(move |app, event| {
            if let tauri::RunEvent::ExitRequested { api, .. } = event {
                if !shutdown_manager.is_finished() {
                    api.prevent_exit();
                    shutdown_manager.request_exit(app.clone());
                }
            }
        });
}
