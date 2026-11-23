//! Isolated synthetic glass/input probe. Does not load app_lib or start a backend.
use std::{fs, path::PathBuf, time::{Duration, Instant}, sync::{Arc,atomic::{AtomicBool,Ordering}}};
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};
mod native_menu_material;

#[link(name = "comctl32")]
extern "system" {
    fn SetWindowSubclass(hwnd:*mut std::ffi::c_void, callback:unsafe extern "system" fn(*mut std::ffi::c_void,u32,usize,isize,usize,usize)->isize, id:usize, data:usize) -> i32;
    fn RemoveWindowSubclass(hwnd:*mut std::ffi::c_void, callback:unsafe extern "system" fn(*mut std::ffi::c_void,u32,usize,isize,usize,usize)->isize, id:usize) -> i32;
    fn DefSubclassProc(hwnd:*mut std::ffi::c_void, message:u32, wparam:usize, lparam:isize) -> isize;
}

unsafe extern "system" fn popup_nonclient(hwnd:*mut std::ffi::c_void, message:u32, wparam:usize, lparam:isize, id:usize, _data:usize) -> isize {
    // This window draws its complete frame in React. A rounded HRGN disables
    // DWM's usual frame suppression; never let classic NC paint cover the menu.
    if message==0x0085 { return 0; } // WM_NCPAINT
    if message==0x0086 { return 1; } // WM_NCACTIVATE: allow activation, skip frame painting
    if message==0x0082 { RemoveWindowSubclass(hwnd,popup_nonclient,id); } // WM_NCDESTROY
    DefSubclassProc(hwnd,message,wparam,lparam)
}

#[link(name = "gdi32")]
extern "system" {
    fn CreateRoundRectRgn(left:i32, top:i32, right:i32, bottom:i32, width:i32, height:i32) -> *mut std::ffi::c_void;
    fn DeleteObject(object:*mut std::ffi::c_void) -> i32;
    fn CreateRectRgn(left:i32,top:i32,right:i32,bottom:i32) -> *mut std::ffi::c_void;
    fn PtInRegion(region:*mut std::ffi::c_void,x:i32,y:i32) -> i32;
}
#[link(name = "user32")]
extern "system" {
    fn SetWindowRgn(hwnd:*mut std::ffi::c_void, region:*mut std::ffi::c_void, redraw:i32) -> i32;
    fn SetWindowPos(hwnd:*mut std::ffi::c_void, after:*mut std::ffi::c_void, x:i32, y:i32, width:i32, height:i32, flags:u32) -> i32;
    fn GetWindowLongPtrW(hwnd:*mut std::ffi::c_void, index:i32) -> isize;
    fn SetWindowLongPtrW(hwnd:*mut std::ffi::c_void, index:i32, value:isize) -> isize;
    fn GetWindowRgn(hwnd:*mut std::ffi::c_void, region:*mut std::ffi::c_void) -> i32;
}
#[repr(C)]
struct BlurBehind { flags:u32, enabled:i32, region:*mut std::ffi::c_void, transition:i32 }
#[link(name="dwmapi")]
extern "system" { fn DwmEnableBlurBehindWindow(hwnd:*mut std::ffi::c_void, blur:*const BlurBehind)->i32; }

fn verify_clip(popup:&tauri::WebviewWindow) -> Result<(),String> {
    let hwnd=popup.hwnd().map_err(|e|e.to_string())?;
    let size=popup.inner_size().map_err(|e|e.to_string())?;
    unsafe {
        let region=CreateRectRgn(0,0,0,0);
        if region.is_null() { return Err("diagnostic region allocation failed".into()); }
        let kind=GetWindowRgn(hwnd.0,region);
        let tl=PtInRegion(region,0,0);let tr=PtInRegion(region,size.width as i32-1,0);
        let bl=PtInRegion(region,0,size.height as i32-1);let br=PtInRegion(region,size.width as i32-1,size.height as i32-1);
        DeleteObject(region);
        eprintln!("actual host region kind={kind} corner inclusion={tl},{tr},{bl},{br}");
    }
    Ok(())
}

fn clip_blur(popup:&tauri::WebviewWindow) -> Result<(),String> {
    let scale=popup.scale_factor().map_err(|e|e.to_string())?;
    let size=popup.inner_size().map_err(|e|e.to_string())?;
    let hwnd=popup.hwnd().map_err(|e|e.to_string())?;
    unsafe {
        let region=CreateRoundRectRgn(0,0,size.width as i32+1,size.height as i32+1,(32.*scale).round() as i32,(32.*scale).round() as i32);
        if region.is_null() { return Err("blur region allocation failed".into()); }
        let blur=BlurBehind {flags:3,enabled:1,region,transition:0};
        let result=DwmEnableBlurBehindWindow(hwnd.0,&blur);
        DeleteObject(region);
        if result<0 { return Err(format!("DWM blur region: {result:#x}")); }
        eprintln!("DWM blur region set to 16px roundrect");
    }
    Ok(())
}

// Tao keeps caption style bits even with decorations(false), hiding the frame
// through non-client layout. An HRGN can expose that caption on activation.
// This fixed-size popup needs no system caption, sizing or system-menu styles.
fn strip_popup_frame(popup:&tauri::WebviewWindow) -> Result<(), String> {
    let hwnd=popup.hwnd().map_err(|e| e.to_string())?;
    unsafe {
        let style=GetWindowLongPtrW(hwnd.0,-16);
        let clean=style & !(0x00C00000isize|0x00040000|0x00080000|0x00020000|0x00010000);
        SetWindowLongPtrW(hwnd.0,-16,clean);
        let extended=GetWindowLongPtrW(hwnd.0,-20);
        let clean_extended=extended & !(0x00000100isize|0x00000200|0x00000001);
        SetWindowLongPtrW(hwnd.0,-20,clean_extended);
        if GetWindowLongPtrW(hwnd.0,-16)!=clean || GetWindowLongPtrW(hwnd.0,-20)!=clean_extended {
            return Err(format!("strip popup frame: {}",std::io::Error::last_os_error()));
        }
        if SetWindowPos(hwnd.0,std::ptr::null_mut(),0,0,0,0,0x0037)==0 {
            return Err(format!("refresh popup frame: {}",std::io::Error::last_os_error()));
        }
        eprintln!("popup frame: style={clean:#x}; caption=false; sizing=false");
    }
    Ok(())
}
fn clip_popup(popup:&tauri::WebviewWindow) -> Result<(), String> {
    let scale=popup.scale_factor().map_err(|e| e.to_string())?;
    let size=popup.inner_size().map_err(|e| e.to_string())?;
    let hwnd=popup.hwnd().map_err(|e| e.to_string())?;
    unsafe {
        let region=CreateRoundRectRgn(0,0,size.width as i32+1,size.height as i32+1,(32.*scale).round() as i32,(32.*scale).round() as i32);
        if region.is_null() { return Err(format!("create rounded region: {}",std::io::Error::last_os_error())); }
        if SetWindowRgn(hwnd.0,region,1)==0 {
            let error=std::io::Error::last_os_error();
            DeleteObject(region);
            return Err(format!("apply rounded region: {error}"));
        }
    }
    eprintln!("native clip: radius={} size={}x{}",16.*scale,size.width,size.height);
    verify_clip(popup)?;
    Ok(())
}
#[link(name = "kernel32")]
extern "system" {
    fn GetModuleHandleW(name:*const u16) -> *mut std::ffi::c_void;
    fn GetProcAddress(module:*mut std::ffi::c_void, name:*const u8) -> *mut std::ffi::c_void;
}

// Test the same older-Windows accent backend present in window-vibrancy 0.8.0.
// This is diagnostic-only; no production fallback has been selected.
fn apply_accent(hwnd:*mut std::ffi::c_void, acrylic:bool) -> Result<(), String> {
    #[repr(C)] struct Policy { state:i32, flags:i32, color:u32, animation:i32 }
    #[repr(C)] struct Data { attribute:i32, data:*mut std::ffi::c_void, size:usize }
    unsafe {
        let name:Vec<u16>="user32.dll\0".encode_utf16().collect();
        let module=GetModuleHandleW(name.as_ptr());
        let address=GetProcAddress(module,b"SetWindowCompositionAttribute\0".as_ptr());
        if address.is_null() { return Err("SetWindowCompositionAttribute unavailable".into()); }
        let function:unsafe extern "system" fn(*mut std::ffi::c_void,*mut Data)->i32=std::mem::transmute(address);
        let mut policy=Policy { state:if acrylic {4} else {3},flags:if acrylic {0} else {2},color:if acrylic {0x01000000} else {0},animation:0 };
        let mut data=Data {attribute:0x13,data:&mut policy as *mut _ as _,size:std::mem::size_of::<Policy>()};
        if function(hwnd,&mut data)==0 { return Err(format!("accent call: {}",std::io::Error::last_os_error())); }
    }
    Ok(())
}

fn wait_file(path: &std::path::Path, name: &str) -> Result<(), String> {
    let start = Instant::now();
    while !path.exists() {
        if start.elapsed() > Duration::from_secs(30) { return Err(format!("Timed out waiting for {name}: {}", path.display())); }
        std::thread::sleep(Duration::from_millis(50));
    }
    eprintln!("ready {name}");
    Ok(())
}

fn main() {
    let mut args = std::env::args().skip(1);
    let port = args.next().expect("fixture port");
    let out = PathBuf::from(args.next().expect("evidence directory"));
    let independent = args.next().as_deref() == Some("independent");
    let contrast = args.next().as_deref() == Some("contrast");
    let base = format!("http://127.0.0.1:{port}/");
    let mut context = tauri::generate_context!();
    let config = &mut context.config_mut().app.windows[0];
    config.url = WebviewUrl::External(format!("{base}owner.html").parse().unwrap());
    config.title = "Genie3D — physical window popup test".into();
    config.x = Some(160.); config.y = Some(160.);
    config.width = 900.; config.height = 600.;
    config.decorations = true;
    config.transparent = false;
    tauri::Builder::default().setup(move |app| {
        let app = app.handle().clone();
        std::thread::spawn(move || {
            let run = || -> Result<(), String> {
                let page = |name: &str| WebviewUrl::External(format!("{base}{name}").parse().unwrap());
                let owner = app.get_webview_window("main").ok_or("owner missing")?;
                wait_file(&out.join("ready-owner"), "owner document")?;
                let contrast_card=if contrast {
                    let card=WebviewWindowBuilder::new(&app,"contrast-card",page("contrast.html"))
                        .title("White / black contrast card — separate background window")
                        .position(800.,300.).inner_size(500.,480.).focused(false).build().map_err(|e|format!("contrast card: {e}"))?;
                    wait_file(&out.join("ready-contrast"),"contrast card")?;
                    owner.set_focus().map_err(|e|e.to_string())?;
                    Some(card)
                } else { None };
                eprintln!("owner HWND lookup: {:?}", owner.hwnd().map_err(|e| format!("owner HWND: {e}"))?);
                eprintln!("popup builder start");
                let builder = WebviewWindowBuilder::new(&app, "probe-view", page("view.html"))
                    .title(if independent { "Genie3D probe independent View" } else { "Genie3D probe native View" })
                    .position(1014., 360.).inner_size(216., 260.)
                    .decorations(false).transparent(true).shadow(false).skip_taskbar(!independent)
                    .resizable(false).minimizable(false).maximizable(false).closable(false)
                    .focused(false).visible(false);
                eprintln!("popup owner assignment start");
                let builder = if independent { builder } else { builder.owner(&owner).map_err(|e| format!("popup owner assignment: {e}"))? };
                eprintln!("popup owner assignment OK; build start");
                let popup = builder.build().map_err(|e| format!("popup build: {e}"))?;
                eprintln!("popup HWND lookup: {:?}", popup.hwnd().map_err(|e| format!("popup HWND: {e}"))?);
                wait_file(&out.join("ready-popup"), "popup renderer")?;
                let (ready_tx,ready_rx)=std::sync::mpsc::channel();
                let frame_popup=popup.clone();
                popup.run_on_main_thread(move || {
                    let result=frame_popup.hwnd().map_err(|e| e.to_string()).and_then(|hwnd| {
                        if unsafe { SetWindowSubclass(hwnd.0,popup_nonclient,0x47e3,0) }==0 {
                            Err(format!("popup non-client subclass: {}",std::io::Error::last_os_error()))
                        } else { Ok(()) }
                    });
                    let _=ready_tx.send(result);
                }).map_err(|e| e.to_string())?;
                ready_rx.recv_timeout(Duration::from_secs(5)).map_err(|e| format!("popup frame readiness: {e}"))??;
                strip_popup_frame(&popup)?;
                let clip_enabled=Arc::new(AtomicBool::new(false));
                let focus_popup=popup.clone();
                let focus_clip=clip_enabled.clone();
                popup.on_window_event(move |event| {
                    if matches!(event,tauri::WindowEvent::Focused(_)) {
                        if let Err(error)=strip_popup_frame(&focus_popup) { eprintln!("focused popup frame error: {error}"); }
                        if focus_clip.load(Ordering::Relaxed) {
                            if let Err(error)=clip_popup(&focus_popup) { eprintln!("focused region restoration: {error}"); }
                        }
                        if let Err(error)=verify_clip(&focus_popup) { eprintln!("focused region diagnostic: {error}"); }
                    }
                });
                let moving_popup=popup.clone();
                owner.on_window_event(move |event| {
                    if matches!(event,tauri::WindowEvent::Moved(_)|tauri::WindowEvent::Resized(_)|tauri::WindowEvent::ScaleFactorChanged {..}) {
                        if let Err(error)=moving_popup.hide() { eprintln!("owner geometry dismissal: {error}"); }
                    }
                });
                fs::write(out.join("native-ready"), format!("mode={}\nowner={:?} size={:?}\npopup={:?} size={:?}\nscale={}\n", if independent {"independent (diagnostic taskbar entry)"} else {"owned"}, owner.inner_position(), owner.inner_size(), popup.inner_position(), popup.inner_size(), owner.scale_factor().unwrap_or(1.))).map_err(|e| e.to_string())?;
                let mut prior = String::new();
                let mut last_dismiss = String::new();
                let start = Instant::now();
                while start.elapsed() < Duration::from_secs(900) {
                    let stage = fs::read_to_string(out.join("control.txt")).unwrap_or_else(|_| "contained".into());
                    let command = stage.trim();
                    let stage = command.lines().next().unwrap_or("contained");
                    if command != prior {
                        eprintln!("stage {stage}");
                        if stage == "quit" { break; }
                        if stage!="reopen" {
                            let (tx,rx)=std::sync::mpsc::channel();
                            popup.run_on_main_thread(move || {native_menu_material::disable();let _=tx.send(());}).map_err(|e|e.to_string())?;
                            rx.recv_timeout(Duration::from_secs(5)).map_err(|e|format!("previous material release: {e}"))?;
                        }
                        if stage == "contained" { popup.hide().map_err(|e| e.to_string())?; }
                        else {
                            if stage!="reopen" { clip_enabled.store(matches!(stage,"accent-rounded"|"accent-region"|"acrylic-rounded"|"composition-rounded"),Ordering::Relaxed); }
                            let origin=owner.inner_position().map_err(|e| e.to_string())?;
                            let scale=owner.scale_factor().map_err(|e| e.to_string())?;
                            popup.set_position(tauri::PhysicalPosition::new(origin.x+(854.*scale).round() as i32,origin.y+(200.*scale).round() as i32)).map_err(|e| e.to_string())?;
                            popup.eval("window.probeReopen?.()".to_string()).map_err(|e| e.to_string())?;
                            // Clear historical comparison clipping before applying this material.
                            // Reopen keeps the previously selected material and shape.
                            if stage != "reopen" {
                                let result=unsafe { SetWindowRgn(popup.hwnd().map_err(|e| e.to_string())?.0,std::ptr::null_mut(),1) };
                                if result==0 { return Err(format!("clear popup region: {}",std::io::Error::last_os_error())); }
                            }
                            if stage == "acrylic" || stage == "acrylic-rounded" { window_vibrancy::apply_acrylic(&popup, None).map_err(|e| format!("apply_acrylic: {e}"))?; }
                            if stage == "acrylic-rounded" {
                                let scale=popup.scale_factor().map_err(|e| e.to_string())?;
                                let size=popup.inner_size().map_err(|e| e.to_string())?;
                                let hwnd=popup.hwnd().map_err(|e| e.to_string())?;
                                unsafe {
                                    let region=CreateRoundRectRgn(0,0,size.width as i32+1,size.height as i32+1,(32.*scale).round() as i32,(32.*scale).round() as i32);
                                    if region.is_null() { return Err(format!("create rounded region: {}",std::io::Error::last_os_error())); }
                                    if SetWindowRgn(hwnd.0,region,1)==0 {
                                        let error=std::io::Error::last_os_error();
                                        DeleteObject(region); // Success transfers ownership to Windows; failure does not.
                                        return Err(format!("apply rounded region: {error}"));
                                    }
                                }
                            }
                            if stage == "clear" { window_vibrancy::clear_acrylic(&popup).map_err(|e| format!("clear_acrylic: {e}"))?; }
                            if stage == "accent-blur" || stage == "accent-acrylic" || stage == "accent-rounded" || stage == "accent-region" {
                                window_vibrancy::clear_acrylic(&popup).map_err(|e| format!("clear_acrylic: {e}"))?;
                                apply_accent(popup.hwnd().map_err(|e| e.to_string())?.0,stage!="accent-blur")?;
                            }
                            if stage == "accent-region" { clip_blur(&popup)?; }
                            if stage == "composition-rounded" {
                                window_vibrancy::clear_acrylic(&popup).map_err(|e|format!("clear system material: {e}"))?;
                                window_vibrancy::clear_blur(&popup).map_err(|e|format!("clear accent material: {e}"))?;
                                let (tx,rx)=std::sync::mpsc::channel();let composition_popup=popup.clone();
                                popup.run_on_main_thread(move || {
                                    let result=(||->Result<(),String> {
                                        let hwnd=composition_popup.hwnd().map_err(|e|e.to_string())?;
                                        let size=composition_popup.inner_size().map_err(|e|e.to_string())?;
                                        let scale=composition_popup.scale_factor().map_err(|e|e.to_string())?;
                                        native_menu_material::enable(hwnd.0,size.width as f32,size.height as f32,(16.*scale) as f32)
                                    })(); let _=tx.send(result);
                                }).map_err(|e|e.to_string())?;
                                rx.recv_timeout(Duration::from_secs(5)).map_err(|e|format!("composition readiness: {e}"))??;
                            }
                            strip_popup_frame(&popup)?;
                            popup.show().map_err(|e| e.to_string())?;
                            // Raise within the ordinary window group without activating or making topmost.
                            // Independent windows otherwise reopen behind the recently focused owner.
                            unsafe {
                                let hwnd=popup.hwnd().map_err(|e| e.to_string())?;
                                if SetWindowPos(hwnd.0,std::ptr::null_mut(),0,0,0,0,0x0013)==0 {
                                    return Err(format!("raise popup without activation: {}",std::io::Error::last_os_error()));
                                }
                            }
                            if clip_enabled.load(Ordering::Relaxed) {
                                // Tauri show/style changes are queued to the event thread. Clip
                                // after those messages, not on the worker before they run.
                                let (clip_tx,clip_rx)=std::sync::mpsc::channel();
                                let final_popup=popup.clone();
                                popup.run_on_main_thread(move || { let _=clip_tx.send(clip_popup(&final_popup)); }).map_err(|e|e.to_string())?;
                                clip_rx.recv_timeout(Duration::from_secs(5)).map_err(|e|format!("final clip readiness: {e}"))??;
                            }
                            verify_clip(&popup)?;
                        }
                        popup.eval(format!("window.probeSetStage?.({stage:?})")).map_err(|e| e.to_string())?;
                        owner.eval(format!("window.probeSetStage?.({stage:?})")).map_err(|e| e.to_string())?;
                        fs::write(out.join("stage.txt"), stage).map_err(|e| e.to_string())?;
                        prior = command.into();
                    }
                    if let Ok(selections) = fs::read_to_string(out.join("selection.json")) {
                        owner.eval(format!("window.probeOwnerSelection?.({selections})")).map_err(|e| e.to_string())?;
                    }
                    if let Ok(dismiss) = fs::read_to_string(out.join("dismiss.json")) {
                        if dismiss != last_dismiss {
                            popup.hide().map_err(|e| e.to_string())?;
                            owner.set_focus().map_err(|e| e.to_string())?;
                            owner.eval("window.probeDismissed?.()".to_string()).map_err(|e| e.to_string())?;
                            fs::write(out.join("dismissed.txt"), format!("visible={}\n{dismiss}",popup.is_visible().unwrap_or(true))).map_err(|e| e.to_string())?;
                            eprintln!("dismissed native popup; returned owner focus");
                            last_dismiss = dismiss;
                        }
                    }
                    std::thread::sleep(Duration::from_millis(150));
                }
                let (tx,rx)=std::sync::mpsc::channel();
                popup.run_on_main_thread(move || {native_menu_material::disable();let _=tx.send(());}).map_err(|e|e.to_string())?;
                rx.recv_timeout(Duration::from_secs(5)).map_err(|e|format!("composition release: {e}"))?;
                popup.destroy().map_err(|e| e.to_string())?;
                if let Some(card)=contrast_card { card.destroy().map_err(|e|e.to_string())?; }
                owner.destroy().map_err(|e| e.to_string())?;
                Ok(())
            };
            match run() { Ok(()) => app.exit(0), Err(e) => { eprintln!("probe failed: {e}"); app.exit(1); } }
        });
        Ok(())
    }).run(context).expect("isolated native menu probe");
}
