//! Selective native hosting for the Model → Instructions → View chain only.
//! The originating renderer retains all business state and callbacks.
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{
    collections::{HashMap, HashSet},
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
use tauri::{AppHandle, Emitter, Manager, WebviewWindow};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Panel {
    Model,
    Instructions,
    View,
}
impl Panel {
    fn name(self) -> &'static str {
        match self {
            Self::Model => "model",
            Self::Instructions => "instructions",
            Self::View => "view",
        }
    }
    fn rank(self) -> usize {
        match self {
            Self::Model => 0,
            Self::Instructions => 1,
            Self::View => 2,
        }
    }
}
#[derive(Debug, Clone, Copy, Deserialize, Serialize)]
pub struct Rect {
    pub left: f64,
    pub top: f64,
    pub right: f64,
    pub bottom: f64,
}
impl Rect {
    fn contains(self, other: Self) -> bool {
        other.left >= self.left
            && other.top >= self.top
            && other.right <= self.right
            && other.bottom <= self.bottom
    }
    fn valid(self) -> bool {
        [self.left, self.top, self.right, self.bottom]
            .iter()
            .all(|n| n.is_finite())
            && self.right >= self.left
            && self.bottom >= self.top
    }
}
#[derive(Clone, Serialize)]
struct Payload {
    session: String,
    panel: Panel,
    revision: u64,
    snapshot: Value,
    focus: bool,
}
struct Host {
    label: String,
    payload: Payload,
    painted: u64,
    visible: bool,
    material_size: Option<(u32, u32)>,
    operation: Arc<Mutex<()>>,
    focus_token: Option<String>,
}
struct Session {
    owner: String,
    hosts: HashMap<Panel, Host>,
    seen: HashSet<String>,
    presentations: HashMap<Panel, u64>,
}
impl Session {
    fn reserve_presentation(&mut self, panel: Panel, sequence: u64) -> Result<(), String> {
        let latest = self.presentations.entry(panel).or_default();
        if sequence <= *latest {
            return Err("superseded menu request".into());
        }
        *latest = sequence;
        Ok(())
    }
}
#[derive(Default)]
pub struct MenuState(Mutex<HashMap<String, Session>>);

fn owner(app: &AppHandle, caller: &WebviewWindow, session: &str) -> Result<String, String> {
    let state = app.state::<MenuState>();
    let sessions = state.0.lock().map_err(|e| e.to_string())?;
    let entry = sessions.get(session).ok_or("stale menu session")?;
    if caller.label() != entry.owner {
        return Err("menu command requires originating window".into());
    }
    Ok(entry.owner.clone())
}
fn close(app: &AppHandle, session: &str, notify: bool) {
    let entry = app
        .state::<MenuState>()
        .0
        .lock()
        .ok()
        .and_then(|mut state| state.remove(session));
    if let Some(entry) = entry {
        if notify {
            let _=app.emit_to(&entry.owner,"model-menu:action",json!({"session":session,"actionId":format!("dismiss-{session}"),"caller":entry.owner,"action":{"type":"model","panel":"model"}}));
        }
        log::info!(
            "model menu session disposed: {session}, hosts={}",
            entry.hosts.len()
        );
        for host in entry.hosts.into_values() {
            if let Some(window) = app.get_webview_window(&host.label) {
                let _ = window.hide();
                let cleanup = window.clone();
                let _ = window.run_on_main_thread(move || {
                    #[cfg(windows)]
                    crate::model_menu_material::disable(cleanup.label());
                    let _ = cleanup.destroy();
                });
            }
        }
    }
}

#[tauri::command]
pub async fn model_menu_begin(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
) -> Result<bool, String> {
    if !cfg!(windows) {
        return Ok(false);
    }
    if window.label().starts_with("model-")
        || session.len() > 64
        || !session
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '-')
    {
        return Err("invalid menu owner/session".into());
    }
    let previous: Vec<String> = app
        .state::<MenuState>()
        .0
        .lock()
        .map_err(|e| e.to_string())?
        .iter()
        .filter(|(_, s)| s.owner == window.label())
        .map(|(id, _)| id.clone())
        .collect();
    for id in previous {
        close(&app, &id, false);
    }
    app.state::<MenuState>()
        .0
        .lock()
        .map_err(|e| e.to_string())?
        .insert(
            session.clone(),
            Session {
                owner: window.label().into(),
                hosts: HashMap::new(),
                seen: HashSet::new(),
                presentations: HashMap::new(),
            },
        );
    log::info!("model menu owner ready: {} / {session}", window.label());
    #[cfg(windows)]
    monitor_session(app.clone(), session);
    Ok(true)
}
#[tauri::command]
pub async fn model_menu_end(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
) -> Result<(), String> {
    log::info!("model menu owner end requested: {session}");
    // Idempotent cleanup also covers StrictMode setup/teardown and failed begin.
    if app
        .state::<MenuState>()
        .0
        .lock()
        .map_err(|e| e.to_string())?
        .contains_key(&session)
    {
        owner(&app, &window, &session)?;
        close(&app, &session, false);
    }
    Ok(())
}
#[tauri::command]
pub async fn model_menu_hide(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
    panel: Panel,
) -> Result<(), String> {
    if owner(&app, &window, &session).is_err() {
        return Ok(());
    }
    let labels = {
        let state = app.state::<MenuState>();
        let mut sessions = state.0.lock().map_err(|e| e.to_string())?;
        sessions
            .get_mut(&session)
            .unwrap()
            .hosts
            .iter_mut()
            .filter(|(kind, _)| kind.rank() >= panel.rank())
            .map(|(_, host)| {
                host.visible = false;
                host.payload.revision += 1;
                host.label.clone()
            })
            .collect::<Vec<_>>()
    };
    for label in labels {
        if let Some(popup) = app.get_webview_window(&label) {
            popup.hide().map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

// Desired placement is tested against the physical owner BEFORE monitor flipping.
fn desired(panel: Panel, anchor: Rect, w: f64, h: f64, gap: f64, top: bool, right: bool) -> Rect {
    let x = if panel == Panel::Model {
        if right {
            anchor.right - w
        } else {
            anchor.left
        }
    } else {
        anchor.right + gap
    };
    let y = if panel == Panel::Model {
        if top {
            anchor.top - h - gap * 2.
        } else {
            anchor.bottom + gap * 2.
        }
    } else {
        anchor.top
    };
    Rect {
        left: x,
        top: y,
        right: x + w,
        bottom: y + h,
    }
}
fn fit_monitor(
    panel: Panel,
    anchor: Rect,
    mut rect: Rect,
    work: Rect,
    gap: f64,
    top: bool,
) -> Rect {
    let w = (rect.right - rect.left)
        .min(work.right - work.left - 16.)
        .max(1.);
    let h = (rect.bottom - rect.top)
        .min(work.bottom - work.top - 16.)
        .max(1.);
    if panel != Panel::Model && rect.left + w > work.right - 8. {
        rect.left = anchor.left - w - gap;
    }
    if panel == Panel::Model && (rect.top < work.top + 8. || rect.top + h > work.bottom - 8.) {
        let other = if top {
            anchor.bottom + gap * 2.
        } else {
            anchor.top - h - gap * 2.
        };
        if other >= work.top + 8. && other + h <= work.bottom - 8. {
            rect.top = other;
        }
    }
    rect.left = rect
        .left
        .clamp(work.left + 8., (work.right - w - 8.).max(work.left + 8.));
    rect.top = rect
        .top
        .clamp(work.top + 8., (work.bottom - h - 8.).max(work.top + 8.));
    rect.right = rect.left + w;
    rect.bottom = rect.top + h;
    rect
}

#[tauri::command]
pub async fn model_menu_present(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
    sequence: u64,
    panel: Panel,
    anchor: Rect,
    caller: String,
    width: f64,
    height: f64,
    placement: String,
    align_right: bool,
    force_native: bool,
    keyboard: bool,
    focus_request: Option<String>,
    snapshot: Value,
) -> Result<bool, String> {
    owner(&app, &window, &session)?;
    if !anchor.valid() || !width.is_finite() || !height.is_finite() || width < 1. || height < 1. {
        return Err("invalid menu geometry".into());
    }
    app.state::<MenuState>()
        .0.lock().map_err(|e| e.to_string())?
        .get_mut(&session).ok_or("stale menu session")?
        .reserve_presentation(panel, sequence)?;
    #[cfg(not(windows))]
    {
        let _ = (
            panel,
            caller,
            placement,
            align_right,
            force_native,
            keyboard,
            focus_request,
            snapshot,
        );
        Ok(false)
    }
    #[cfg(windows)]
    {
        tauri::async_runtime::spawn_blocking(move || {
            present_windows(
                app,
                window,
                session,
                sequence,
                panel,
                anchor,
                caller,
                width,
                height,
                placement == "top",
                align_right,
                force_native,
                keyboard,
                focus_request,
                snapshot,
            )
        })
        .await
        .map_err(|e| format!("menu host task: {e}"))?
    }
}

#[cfg(windows)]
fn present_windows(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
    sequence: u64,
    panel: Panel,
    anchor: Rect,
    caller: String,
    width: f64,
    height: f64,
    top: bool,
    right: bool,
    force_native: bool,
    keyboard: bool,
    focus_request: Option<String>,
    snapshot: Value,
) -> Result<bool, String> {
    use tauri::{PhysicalPosition, PhysicalSize, WebviewUrl, WebviewWindowBuilder};
    let caller_allowed = {
        let state = app.state::<MenuState>();
        let sessions = state.0.lock().map_err(|e| e.to_string())?;
        let entry = sessions.get(&session).ok_or("stale menu session")?;
        caller == entry.owner
            || entry
                .hosts
                .iter()
                .any(|(kind, h)| h.label == caller && h.visible && kind.rank() < panel.rank())
    };
    if !caller_allowed {
        return Err("anchor caller outside menu chain".into());
    }
    let source = app
        .get_webview_window(&caller)
        .ok_or("anchor window missing")?;
    let origin = source
        .inner_position()
        .map_err(|e| format!("anchor client origin: {e}"))?;
    let scale = source
        .scale_factor()
        .map_err(|e| format!("anchor scale: {e}"))?;
    let anchor = Rect {
        left: origin.x as f64 + anchor.left * scale,
        top: origin.y as f64 + anchor.top * scale,
        right: origin.x as f64 + anchor.right * scale,
        bottom: origin.y as f64 + anchor.bottom * scale,
    };
    let (work, target_scale) = work_area(anchor)?;
    let proposed = desired(
        panel,
        anchor,
        width * target_scale,
        height * target_scale,
        4. * target_scale,
        top,
        right,
    );
    let pos = window.outer_position().map_err(|e| e.to_string())?;
    let size = window.outer_size().map_err(|e| e.to_string())?;
    let frame = Rect {
        left: pos.x as f64,
        top: pos.y as f64,
        right: pos.x as f64 + size.width as f64,
        bottom: pos.y as f64 + size.height as f64,
    };
    if !force_native && frame.contains(proposed) {
        return Ok(false);
    }
    let rect = fit_monitor(panel, anchor, proposed, work, 4. * target_scale, top);
    let physical = (
        ((rect.right - rect.left).round() as u32).max(1),
        ((rect.bottom - rect.top).round() as u32).max(1),
    );
    let (label, payload, operation) = {
        let state = app.state::<MenuState>();
        let mut sessions = state.0.lock().map_err(|e| e.to_string())?;
        let entry = sessions.get_mut(&session).ok_or("stale menu session")?;
        if entry.presentations.get(&panel) != Some(&sequence) {
            return Err("superseded menu request".into());
        }
        let host = entry.hosts.entry(panel).or_insert_with(|| Host {
            label: format!("model-menu-{session}-{}-popup", panel.name()),
            payload: Payload {
                session: session.clone(),
                panel,
                revision: 0,
                snapshot: Value::Null,
                focus: false,
            },
            painted: 0,
            visible: false,
            material_size: None,
            operation: Arc::new(Mutex::new(())),
            focus_token: None,
        });
        host.payload = Payload {
            session: session.clone(),
            panel,
            revision: host.payload.revision + 1,
            snapshot,
            focus: keyboard && (!host.visible || host.focus_token != focus_request),
        };
        (
            host.label.clone(),
            host.payload.clone(),
            host.operation.clone(),
        )
    };
    let revision = payload.revision;
    let _operation = operation.lock().map_err(|e| e.to_string())?;
    let material_changed = {
        let state = app.state::<MenuState>();
        let sessions = state.0.lock().map_err(|e| e.to_string())?;
        let host = sessions
            .get(&session)
            .and_then(|s| s.hosts.get(&panel))
            .ok_or("menu closed before presentation")?;
        if host.payload.revision != revision {
            return Err("superseded menu presentation".into());
        }
        host.material_size != Some(physical)
    };
    let new = app.get_webview_window(&label).is_none();
    let run = || -> Result<bool, String> {
        let popup = if new {
            log::info!("model menu {panel:?}: owner assignment / creation");
            let popup = WebviewWindowBuilder::new(&app, &label, WebviewUrl::default())
                .title(format!("Genie3D {} menu", panel.name()))
                .inner_size(width, height)
                .decorations(false)
                .transparent(true)
                .shadow(false)
                .skip_taskbar(true)
                .resizable(false)
                .minimizable(false)
                .maximizable(false)
                .focused(false)
                .visible(false)
                .owner(&window)
                .map_err(|e| format!("menu owner assignment: {e}"))?
                .on_page_load(|window, event| {
                    log::debug!("menu page load {}: {:?}", window.label(), event.event())
                })
                .on_navigation(|url| {
                    url.scheme() == "tauri"
                        || url.host_str() == Some("tauri.localhost")
                        || (cfg!(debug_assertions)
                            && matches!(url.host_str(), Some("127.0.0.1" | "localhost")))
                })
                .build()
                .map_err(|e| format!("menu popup creation: {e}"))?;
            log::info!(
                "model menu {panel:?}: HWND lookup {:?}",
                popup.hwnd().map_err(|e| format!("menu HWND: {e}"))?
            );
            popup
        } else {
            app.get_webview_window(&label)
                .ok_or("native menu disappeared")?
        };
        popup
            .set_position(PhysicalPosition::new(
                rect.left.round() as i32,
                rect.top.round() as i32,
            ))
            .map_err(|e| format!("menu position: {e}"))?;
        popup
            .set_size(PhysicalSize::new(physical.0, physical.1))
            .map_err(|e| format!("menu size: {e}"))?;
        if !new {
            popup
                .emit_to(&label, "model-menu:snapshot", &payload)
                .map_err(|e| format!("menu snapshot: {e}"))?;
        }
        let start = Instant::now();
        loop {
            let state = app.state::<MenuState>();
            let sessions = state.0.lock().map_err(|e| e.to_string())?;
            let host = sessions
                .get(&session)
                .and_then(|s| s.hosts.get(&panel))
                .ok_or("menu closed during readiness")?;
            if host.payload.revision != payload.revision {
                return Err("superseded menu presentation".into());
            }
            if host.painted >= payload.revision {
                break;
            }
            drop(sessions);
            if start.elapsed() > Duration::from_secs(5) {
                return Err(format!(
                    "menu renderer paint readiness timeout: {panel:?} revision {}",
                    payload.revision
                ));
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        log::debug!(
            "model menu {panel:?}: renderer painted revision {}",
            payload.revision
        );
        let ui = popup.clone();
        let app_ui = app.clone();
        let session_ui = session.clone();
        let (tx, rx) = std::sync::mpsc::channel();
        popup
            .run_on_main_thread(move || {
                let result = (|| {
                    let state = app_ui.state::<MenuState>();
                    let sessions = state.0.lock().map_err(|e| e.to_string())?;
                    let host = sessions
                        .get(&session_ui)
                        .and_then(|s| s.hosts.get(&panel))
                        .ok_or("menu closed before show")?;
                    if host.payload.revision != payload.revision {
                        return Err("superseded menu show".into());
                    }
                    drop(sessions);
                    if let Some(host) = state
                        .0
                        .lock()
                        .map_err(|e| e.to_string())?
                        .get_mut(&session_ui)
                        .and_then(|s| s.hosts.get_mut(&panel))
                    {
                        host.visible = true;
                    }
                    if material_changed {
                        crate::model_menu_material::prepare(&ui)?;
                    }
                    crate::model_menu_material::show(&ui)?;
                    if payload.focus {
                        ui.set_focus().map_err(|e| e.to_string())?;
                        // Window activation does not focus WebView2's input
                        // controller. Hover-created hosts start unfocused.
                        ui.as_ref().set_focus().map_err(|e| e.to_string())?;
                        crate::model_menu_material::restore_clip(&ui)?;
                    }
                    let labels = {
                        let sessions = state.0.lock().map_err(|e| e.to_string())?;
                        let entry = sessions
                            .get(&session_ui)
                            .ok_or("menu closed during stacking")?;
                        let mut hosts = entry
                            .hosts
                            .iter()
                            .filter(|(_, h)| h.visible)
                            .collect::<Vec<_>>();
                        hosts.sort_by_key(|(kind, _)| kind.rank());
                        hosts
                            .into_iter()
                            .map(|(_, h)| h.label.clone())
                            .collect::<Vec<_>>()
                    };
                    for label in labels {
                        if let Some(host) = app_ui.get_webview_window(&label) {
                            crate::model_menu_material::raise(&host)?;
                        }
                    }
                    Ok::<_, String>(())
                })();
                let _ = tx.send(result);
            })
            .map_err(|e| format!("menu UI dispatch: {e}"))?;
        rx.recv_timeout(Duration::from_secs(5))
            .map_err(|e| format!("menu material/show readiness: {e}"))??;
        let state = app.state::<MenuState>();
        let mut sessions = state.0.lock().map_err(|e| e.to_string())?;
        let host = sessions
            .get_mut(&session)
            .and_then(|s| s.hosts.get_mut(&panel))
            .ok_or("menu closed after show")?;
        host.visible = true;
        host.material_size = Some(physical);
        if keyboard {
            host.focus_token = focus_request.clone();
        }
        Ok(true)
    };
    let result = run();
    if let Err(error) = &result {
        log::error!("model menu {panel:?}: {error}");
        let entry = app.state::<MenuState>().0.lock().ok().and_then(|mut s| {
            s.get_mut(&session).and_then(|s| {
                if s.hosts
                    .get(&panel)
                    .is_some_and(|h| h.payload.revision == revision)
                {
                    s.hosts.remove(&panel)
                } else {
                    None
                }
            })
        });
        if let Some(host) = entry {
            if let Some(popup) = app.get_webview_window(&host.label) {
                let cleanup = popup.clone();
                let _ = popup.run_on_main_thread(move || {
                    crate::model_menu_material::disable(cleanup.label());
                    let _ = cleanup.destroy();
                });
            }
        }
    }
    result
}

#[tauri::command]
pub fn model_menu_ready(app: AppHandle, window: WebviewWindow) -> Result<Value, String> {
    let state = app.state::<MenuState>();
    let sessions = state.0.lock().map_err(|e| e.to_string())?;
    let host = sessions
        .values()
        .flat_map(|s| s.hosts.values())
        .find(|h| h.label == window.label())
        .ok_or("unowned menu renderer")?;
    log::debug!("model menu renderer ready: {}", window.label());
    serde_json::to_value(&host.payload).map_err(|e| e.to_string())
}
#[tauri::command]
pub fn model_menu_painted(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
    revision: u64,
) -> Result<(), String> {
    let state = app.state::<MenuState>();
    let mut sessions = state.0.lock().map_err(|e| e.to_string())?;
    let host = sessions
        .get_mut(&session)
        .and_then(|s| s.hosts.values_mut().find(|h| h.label == window.label()))
        .ok_or("stale menu paint")?;
    if revision == host.payload.revision {
        host.painted = revision;
    }
    Ok(())
}
#[tauri::command]
pub fn model_menu_action(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
    action_id: String,
    action: Value,
) -> Result<(), String> {
    let state = app.state::<MenuState>();
    let mut sessions = state.0.lock().map_err(|e| e.to_string())?;
    let entry = sessions.get_mut(&session).ok_or("stale menu action")?;
    let source = entry
        .hosts
        .iter()
        .find(|(_, h)| h.label == window.label() && h.visible)
        .map(|(p, _)| *p)
        .ok_or("inactive menu source")?;
    let kind = action
        .get("type")
        .and_then(Value::as_str)
        .ok_or("missing menu action type")?;
    let target = action
        .get("panel")
        .and_then(Value::as_str)
        .ok_or("missing menu action panel")?;
    let valid = match kind {
        "open" => {
            (source == Panel::Model && target == "instructions")
                || (source == Panel::Instructions && target == "view")
        }
        "model" | "download" | "manager" | "trim" => source == Panel::Model && target == "model",
        "view" => source == Panel::View && target == "view",
        "enter" | "leave" | "back" => target == source.name(),
        _ => false,
    };
    if !valid || action_id.len() > 80 {
        return Err("invalid menu action".into());
    }
    if !entry.seen.insert(action_id.clone()) {
        return Ok(());
    }
    let owner = entry.owner.clone();
    drop(sessions);
    app.emit_to(
        owner,
        "model-menu:action",
        json!({"session":session,"actionId":action_id,"caller":window.label(),"action":action}),
    )
    .map_err(|e| e.to_string())
}
#[tauri::command]
pub async fn model_menu_focus(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
    panel: Panel,
    trigger: Panel,
) -> Result<(), String> {
    owner(&app, &window, &session)?;
    let label = app
        .state::<MenuState>()
        .0
        .lock()
        .map_err(|e| e.to_string())?
        .get(&session)
        .and_then(|s| s.hosts.get(&panel))
        .filter(|h| h.visible)
        .map(|h| h.label.clone())
        .ok_or("focus host missing")?;
    let popup = app
        .get_webview_window(&label)
        .ok_or("focus window missing")?;
    popup.set_focus().map_err(|e| e.to_string())?;
    popup.as_ref().set_focus().map_err(|e| e.to_string())?;
    #[cfg(windows)]
    crate::model_menu_material::restore_clip(&popup)?;
    popup
        .eval(format!(
            "document.querySelector('[data-menu-trigger=\"{}\"]')?.focus()",
            trigger.name()
        ))
        .map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn model_menu_focus_owner(
    app: AppHandle,
    window: WebviewWindow,
    session: String,
) -> Result<(), String> {
    owner(&app, &window, &session)?;
    window.set_focus().map_err(|e| e.to_string())?;
    window.as_ref().set_focus().map_err(|e| e.to_string())
}

pub fn owner_event(window: &tauri::Window, event: &tauri::WindowEvent) {
    if window.label().starts_with("model-menu-") && matches!(event, tauri::WindowEvent::Destroyed) {
        #[cfg(windows)]
        crate::model_menu_material::disable(window.label());
        let app = window.app_handle();
        let ids = app
            .state::<MenuState>()
            .0
            .lock()
            .map(|s| {
                s.iter()
                    .filter(|(_, s)| s.hosts.values().any(|h| h.label == window.label()))
                    .map(|(id, _)| id.clone())
                    .collect::<Vec<_>>()
            })
            .unwrap_or_default();
        for id in ids {
            log::info!("model menu owner event dismissal: {id}, {event:?}");
            close(app, &id, true);
        }
    }
    #[cfg(windows)]
    if window.label().starts_with("model-menu-") && matches!(event, tauri::WindowEvent::Focused(_))
    {
        if let Some(popup) = window.app_handle().get_webview_window(window.label()) {
            if let Err(error) = crate::model_menu_material::restore_clip(&popup) {
                log::error!("menu focus clip: {error}");
            }
        }
    }
    if matches!(
        event,
        tauri::WindowEvent::Moved(_)
            | tauri::WindowEvent::Resized(_)
            | tauri::WindowEvent::ScaleFactorChanged { .. }
            | tauri::WindowEvent::CloseRequested { .. }
            | tauri::WindowEvent::Destroyed
    ) {
        let app = window.app_handle();
        let ids = app
            .state::<MenuState>()
            .0
            .lock()
            .map(|s| {
                s.iter()
                    .filter(|(_, s)| s.owner == window.label())
                    .map(|(id, _)| id.clone())
                    .collect::<Vec<_>>()
            })
            .unwrap_or_default();
        for id in ids {
            close(app, &id, true);
        }
    }
}

pub fn owner_navigation(app: &AppHandle, label: &str) {
    let ids = app
        .state::<MenuState>()
        .0
        .lock()
        .map(|s| {
            s.iter()
                .filter(|(_, s)| s.owner == label)
                .map(|(id, _)| id.clone())
                .collect::<Vec<_>>()
        })
        .unwrap_or_default();
    for id in ids {
        log::info!("model menu navigation dismissal: {id}, {label}");
        close(app, &id, true);
    }
}

#[cfg(windows)]
mod win {
    use super::Rect;
    #[repr(C)]
    #[derive(Default)]
    pub struct NativeRect {
        pub left: i32,
        pub top: i32,
        pub right: i32,
        pub bottom: i32,
    }
    #[repr(C)]
    pub struct MonitorInfo {
        pub size: u32,
        pub monitor: NativeRect,
        pub work: NativeRect,
        pub flags: u32,
    }
    #[repr(C)]
    #[derive(Default)]
    pub struct Point {
        pub x: i32,
        pub y: i32,
    }
    #[link(name = "user32")]
    extern "system" {
        pub fn MonitorFromRect(rect: *const NativeRect, flags: u32) -> isize;
        pub fn GetMonitorInfoW(monitor: isize, info: *mut MonitorInfo) -> i32;
        pub fn GetForegroundWindow() -> isize;
        pub fn GetAncestor(window: isize, flags: u32) -> isize;
        pub fn GetAsyncKeyState(key: i32) -> i16;
        pub fn GetCursorPos(point: *mut Point) -> i32;
        pub fn GetWindowRect(window: isize, rect: *mut NativeRect) -> i32;
        pub fn IsIconic(window: isize) -> i32;
        pub fn IsWindowVisible(window: isize) -> i32;
    }
    #[link(name = "shcore")]
    extern "system" {
        pub fn GetDpiForMonitor(monitor: isize, kind: i32, x: *mut u32, y: *mut u32) -> i32;
    }
    impl From<NativeRect> for Rect {
        fn from(r: NativeRect) -> Self {
            Self {
                left: r.left as f64,
                top: r.top as f64,
                right: r.right as f64,
                bottom: r.bottom as f64,
            }
        }
    }
}
#[cfg(windows)]
fn work_area(anchor: Rect) -> Result<(Rect, f64), String> {
    use win::*;
    let rect = NativeRect {
        left: anchor.left.floor() as i32,
        top: anchor.top.floor() as i32,
        right: anchor.right.ceil() as i32,
        bottom: anchor.bottom.ceil() as i32,
    };
    let monitor = unsafe { MonitorFromRect(&rect, 2) };
    let mut info = MonitorInfo {
        size: std::mem::size_of::<MonitorInfo>() as u32,
        monitor: NativeRect::default(),
        work: NativeRect::default(),
        flags: 0,
    };
    if monitor == 0 || unsafe { GetMonitorInfoW(monitor, &mut info) } == 0 {
        return Err(format!(
            "anchor monitor work area: {}",
            std::io::Error::last_os_error()
        ));
    }
    let (mut x, mut y) = (96, 96);
    let result = unsafe { GetDpiForMonitor(monitor, 0, &mut x, &mut y) };
    if result < 0 {
        return Err(format!("anchor monitor DPI: {result:#x}"));
    }
    Ok((info.work.into(), x as f64 / 96.))
}
#[cfg(windows)]
fn monitor_session(app: AppHandle, session: String) {
    std::thread::spawn(move || {
        use win::*;
        let mut previous_down = unsafe { GetAsyncKeyState(1) < 0 || GetAsyncKeyState(2) < 0 };
        let mut outside_since: Option<Instant> = None;
        loop {
            std::thread::sleep(Duration::from_millis(30));
            let labels = {
                let state = app.state::<MenuState>();
                let sessions = match state.0.lock() {
                    Ok(s) => s,
                    Err(_) => return,
                };
                let Some(entry) = sessions.get(&session) else {
                    return;
                };
                std::iter::once(entry.owner.clone())
                    .chain(entry.hosts.values().map(|h| h.label.clone()))
                    .collect::<Vec<_>>()
            };
            let windows: Vec<isize> = labels
                .iter()
                .filter_map(|l| app.get_webview_window(l))
                .filter_map(|w| w.hwnd().ok().map(|h| h.0 as isize))
                .collect();
            let foreground = unsafe { GetAncestor(GetForegroundWindow(), 2) }; // GA_ROOT, no root-owner conflation.
                                                                               // Activation can briefly report zero or the previous popup while
                                                                               // Windows destroys/replaces a host. Only a stable foreign root is
                                                                               // application deactivation; zero is not evidence of another app.
            let foreign = foreground != 0 && !windows.contains(&foreground);
            if foreign {
                outside_since.get_or_insert_with(Instant::now);
            } else {
                outside_since = None;
            }
            let mut dismiss = windows
                .first()
                .is_none_or(|owner| unsafe { IsIconic(*owner) != 0 })
                || outside_since.is_some_and(|since| since.elapsed() >= Duration::from_millis(120));
            let down = unsafe { GetAsyncKeyState(1) < 0 || GetAsyncKeyState(2) < 0 };
            if down && !previous_down {
                let mut point = Point::default();
                if unsafe { GetCursorPos(&mut point) } != 0 {
                    let within = windows.iter().any(|hwnd| {
                        let mut r = NativeRect::default();
                        (unsafe {
                            IsWindowVisible(*hwnd) != 0 && GetWindowRect(*hwnd, &mut r) != 0
                        }) && point.x >= r.left
                            && point.x < r.right
                            && point.y >= r.top
                            && point.y < r.bottom
                    });
                    dismiss |= !within;
                }
            }
            previous_down = down;
            if dismiss {
                log::info!("model menu native dismissal: {session}, foreground={foreground:#x}, chain={windows:?}, foreign={foreign}, mouse_down={down}, previous_down={previous_down}");
                close(&app, &session, true);
                return;
            }
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn delayed_requests_cannot_supersede_the_active_presentation() {
        let mut session = Session {
            owner: "main".into(), hosts: HashMap::new(), seen: HashSet::new(),
            presentations: HashMap::new(),
        };
        assert!(session.reserve_presentation(Panel::Model, 2).is_ok());
        assert!(session.reserve_presentation(Panel::Model, 1).is_err());
        assert!(session.reserve_presentation(Panel::Model, 2).is_err());
        assert_eq!(session.presentations[&Panel::Model], 2);
        assert!(session.reserve_presentation(Panel::Instructions, 3).is_ok());
        assert!(session.reserve_presentation(Panel::Model, 4).is_ok());
        assert_eq!(session.presentations[&Panel::Model], 4);
    }
    #[test]
    fn escape_is_decided_before_monitor_flip() {
        let a = Rect {
            left: 850.,
            top: 400.,
            right: 894.,
            bottom: 444.,
        };
        let p = desired(Panel::Instructions, a, 220., 104., 4., false, false);
        assert!(!Rect {
            left: 0.,
            top: 0.,
            right: 900.,
            bottom: 700.
        }
        .contains(p));
        assert!(Rect {
            left: 0.,
            top: 0.,
            right: 1920.,
            bottom: 1040.
        }
        .contains(p));
    }
    #[test]
    fn negative_monitor_flips_and_respects_taskbar_work_area() {
        let work = Rect {
            left: -1920.,
            top: -200.,
            right: 0.,
            bottom: 840.,
        };
        let a = Rect {
            left: -80.,
            top: 780.,
            right: -20.,
            bottom: 824.,
        };
        let p = fit_monitor(
            Panel::View,
            a,
            desired(Panel::View, a, 216., 260., 4., false, false),
            work,
            4.,
            false,
        );
        assert!(p.right < a.left);
        assert!(work.contains(p));
        assert_eq!(p.bottom, 832.);
    }
    #[test]
    fn oversized_panel_scrolls_only_at_monitor_limit() {
        let work = Rect {
            left: 0.,
            top: 0.,
            right: 800.,
            bottom: 600.,
        };
        let a = Rect {
            left: 20.,
            top: 500.,
            right: 60.,
            bottom: 544.,
        };
        let p = fit_monitor(
            Panel::Model,
            a,
            desired(Panel::Model, a, 248., 1000., 4., true, false),
            work,
            4.,
            true,
        );
        assert_eq!(p.bottom - p.top, 584.);
        assert!(work.contains(p));
    }
}
