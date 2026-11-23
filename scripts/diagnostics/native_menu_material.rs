//! Isolated compositor candidate: clip the backdrop visual itself, not just HWND.
use std::cell::RefCell;
use windows::{core::Interface, System::DispatcherQueueController, UI::Composition::{Compositor,Desktop::DesktopWindowTarget}, Win32::{Foundation::HWND,System::WinRT::{CreateDispatcherQueueController,DispatcherQueueOptions,DQTYPE_THREAD_CURRENT,DQTAT_COM_STA,Composition::ICompositorDesktopInterop}}};
use windows_numerics::Vector2;

#[link(name="dwmapi")]
extern "system" { fn DwmSetWindowAttribute(hwnd:*mut std::ffi::c_void,attribute:u32,value:*const i32,size:u32)->i32; }

struct Material {
    hwnd:*mut std::ffi::c_void,
    _compositor:Compositor,
    _target:DesktopWindowTarget,
    _dispatcher:Option<DispatcherQueueController>,
}
impl Drop for Material {
    fn drop(&mut self) {
        if let Err(error)=self._target.Close() { eprintln!("composition target close: {error}"); }
        let disabled=0i32;
        let result=unsafe {DwmSetWindowAttribute(self.hwnd,17,&disabled,4)};
        if result<0 { eprintln!("disable host-backdrop brush: {result:#x}"); }
    }
}
thread_local! { static MATERIAL:RefCell<Option<Material>>=const { RefCell::new(None) }; }

pub fn enable(hwnd:*mut std::ffi::c_void,width:f32,height:f32,radius:f32)->Result<(),String> {
    let create=||->windows::core::Result<Material> {
        let dispatcher=match windows::System::DispatcherQueue::GetForCurrentThread() {
            Ok(_)=>None,
            Err(_)=>Some(unsafe {CreateDispatcherQueueController(DispatcherQueueOptions {
                dwSize:std::mem::size_of::<DispatcherQueueOptions>() as u32,
                threadType:DQTYPE_THREAD_CURRENT,apartmentType:DQTAT_COM_STA,
            })?}),
        };
        let compositor=Compositor::new()?;
        let interop:ICompositorDesktopInterop=compositor.cast()?;
        let target=unsafe { interop.CreateDesktopWindowTarget(HWND(hwnd),false)? };
        let root=compositor.CreateSpriteVisual()?;
        root.SetSize(Vector2 {X:width,Y:height})?;
        root.SetBrush(&compositor.CreateHostBackdropBrush()?)?;
        let geometry=compositor.CreateRoundedRectangleGeometry()?;
        geometry.SetSize(Vector2 {X:width,Y:height})?;
        geometry.SetCornerRadius(Vector2 {X:radius,Y:radius})?;
        root.SetClip(&compositor.CreateGeometricClipWithGeometry(&geometry)?)?;
        target.SetRoot(&root)?;
        Ok(Material {hwnd,_compositor:compositor,_target:target,_dispatcher:dispatcher})
    };
    let enabled=1i32;
    let result=unsafe {DwmSetWindowAttribute(hwnd,17,&enabled,4)};
    if result<0 { return Err(format!("enable host-backdrop brush: {result:#x}")); }
    let material=create().map_err(|e|format!("clipped composition material: {e}"))?;
    MATERIAL.with(|slot|*slot.borrow_mut()=Some(material));
    eprintln!("composition backdrop visual: {width}x{height}, rounded clip radius={radius}");
    Ok(())
}

pub fn disable() { MATERIAL.with(|slot|*slot.borrow_mut()=None); }
