"""Synthetic native glass/input fixture; no Genie3D backend or user content."""
from __future__ import annotations

import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import threading


def build_probe(root: Path, build: Path) -> Path:
    """Build outside Tauri's watched source tree; share only its ignored target cache."""
    build.mkdir(parents=True, exist_ok=True)
    (build / "Cargo.toml").write_text('''[package]
name = "genie_native_menu_probe"
version = "0.1.0"
edition = "2021"
[dependencies]
tauri = "=2.11.5"
window-vibrancy = "=0.8.0"
windows = { version = "=0.61.3", features = ["Foundation", "System", "UI_Composition", "UI_Composition_Desktop", "Win32_Foundation", "Win32_System_WinRT", "Win32_System_WinRT_Composition"] }
windows-numerics = "=0.2.0"
[build-dependencies]
tauri-build = "=2.6.3"
''')
    (build / "build.rs").write_text('''fn main() {
    let windows = tauri_build::WindowsAttributes::new().app_manifest(include_str!("probe.manifest"));
    tauri_build::try_build(tauri_build::Attributes::new().windows_attributes(windows)).expect("probe resources");
}''')
    src = build / "src"
    src.mkdir(exist_ok=True)
    (src / "main.rs").write_bytes((root / "scripts/diagnostics/native_menu_probe.rs").read_bytes())
    (src / "native_menu_material.rs").write_bytes((root / "scripts/diagnostics/native_menu_material.rs").read_bytes())
    icons = build / "icons"
    icons.mkdir(exist_ok=True)
    (icons / "icon.ico").write_bytes((root / "genie3d-app/src-tauri/icons/icon.ico").read_bytes())
    (build / "tauri.conf.json").write_text(json.dumps({
        "productName": "Genie3D synthetic native menu probe", "version": "0.1.0", "identifier": "com.genie3d.synthetic-probe",
        "build": {"frontendDist": str(root / "genie3d-app/dist")},
        "app": {"windows": [{"label": "main", "title": "Synthetic probe", "decorations": False, "transparent": False}]},
        "bundle": {"active": False, "icon": []},
    }, indent=2))
    manifest = build / "probe.manifest"
    manifest.write_text('''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0" processorArchitecture="*" publicKeyToken="6595b64144ccf1df" language="*"/></dependentAssembly></dependency>
<application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings><dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness></windowsSettings></application>
</assembly>''')
    target = root / "genie3d-app/src-tauri/target"
    command = ["cargo", "build", "--manifest-path", str(build / "Cargo.toml"), "--target-dir", str(target), "--offline"]
    if (build / "Cargo.lock").exists():
        command.append("--locked")
    subprocess.run(command, cwd=build, check=True)
    return target / "debug/genie_native_menu_probe.exe"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--contrast", action="store_true", help="Open an independent white/black contrast card behind the real owner and popup.")
    parser.add_argument("--independent", action="store_true", help="Compare an independent top-level window, with diagnostic taskbar entry, against owned mode.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    out = Path(args.output).resolve()
    if out.exists() and any(out.iterdir()):
        parser.error("Use a fresh evidence directory; old readiness receipts cannot be reused.")
    out.mkdir(parents=True, exist_ok=True)
    exe = build_probe(root, out.parent / "probe-build")
    if args.build_only:
        print(exe)
        return 0
    app = root / "genie3d-app"
    picker = (app / "src/components/ModelPicker.tsx").read_text(encoding="utf-8")
    options = re.search(r"export const VIEW_OPTIONS: ViewOption\[\] = (\[.*?\n\]);", picker, re.S)[1]
    fixture = r'''
import React from 'react';
import {createRoot} from 'react-dom/client';
import {ModelInstructionsMenu} from './src/components/ModelInstructionsMenu';
let lastInput = null, lastKey = null, applyView = ()=>{};
for (const type of ['click','keydown']) document.addEventListener(type, e => {lastInput={type,isTrusted:e.isTrusted,key:e.key,x:e.clientX,y:e.clientY,detail:e.detail};if(type==='keydown')lastKey={key:e.key,isTrusted:e.isTrusted};if(source==='popup'&&type==='keydown'&&e.key==='Escape')fetch('/dismiss',{method:'POST',body:JSON.stringify({reason:'Escape',isTrusted:e.isTrusted})})}, true);
const source = location.pathname.includes('owner') ? 'owner' : 'popup';
let selected='auto', count=0;
const anchor=document.createElement('button'); document.body.append(anchor);
const options=__OPTIONS__;
function Fixture(){
 const [view,setView]=React.useState('auto');
 applyView=id=>{selected=id;setView(id)};
 return <ModelInstructionsMenu anchor={anchor} options={options} viewMode={view} onClose={()=>{}} onEnter={()=>{}} onLeave={()=>{}}
 onSelect={id=>{selected=id;count++;setView(id);fetch('/select',{method:'POST',body:JSON.stringify({source,id,count,lastInput,lastKey})})}}/>;
}
createRoot(document.getElementById('root')).render(<Fixture/>);
async function report(stage){await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const panel=document.querySelector('[data-model-submenu="view"]');if(!panel)return;const css=getComputedStyle(panel);await fetch('/report',{method:'POST',body:JSON.stringify({source,stage,selected,count,rect:panel.getBoundingClientRect().toJSON(),rows:[...panel.querySelectorAll('button')].map(r=>({text:r.textContent,height:r.getBoundingClientRect().height,checked:r.getAttribute('aria-checked')})),glass:{background:css.backgroundImage,filter:css.backdropFilter,border:css.border,borderRadius:css.borderRadius,font:css.fontFamily}})});}
window.probeSetStage=stage=>{document.body.dataset.stage=stage;document.getElementById('stage').textContent=stage==='contained'?'Contained CSS reference':'Native popup · crosses the window edge';return report(stage)};
window.probeOwnerSelection=events=>{const event=events.at(-1);if(!event)return;applyView(event.id);document.getElementById('selection').textContent='Owner received: '+options.find(o=>o.id===event.id)?.label+' | events: '+events.length+' | trusted: '+event.lastInput?.isTrusted;};
window.probeDismissed=()=>{document.getElementById('selection').textContent+=' | popup closed; focus returned';};
window.probeReopen=()=>{open();};
function open(){const trigger=document.querySelector('[aria-haspopup="menu"]');if(!trigger){requestAnimationFrame(open);return;}trigger.click();requestAnimationFrame(()=>requestAnimationFrame(()=>fetch('/ready/'+source,{method:'POST'})));}
open();
'''.replace("__OPTIONS__", options)
    esbuild = root / "Genie3D-Companion/apps/pwa/node_modules/@esbuild/win32-x64/esbuild.exe"
    js = subprocess.run([str(esbuild), "--bundle", "--loader=tsx", "--jsx=automatic", '--define:process.env.NODE_ENV="production"'],
                        cwd=app, input=fixture.encode(), capture_output=True, check=True).stdout
    css = (app / "src/styles/globals.css").read_bytes()
    common = '<meta charset=utf-8><link rel=stylesheet href=/style.css><style>html,body,#root{background:transparent!important}#root{height:auto!important}body{margin:0}[data-model-submenu=instructions],body>button{visibility:hidden}[data-model-submenu=view]{left:0!important;top:0!important;max-width:none!important;max-height:none!important}.readout{position:absolute;left:12px;top:12px;font:12px system-ui;color:white;z-index:0}</style><div id=root></div><span id=stage class=readout>contained</span><pre id=selection style="position:absolute;left:12px;bottom:12px;color:white;font:11px monospace;white-space:pre-wrap;max-width:490px"></pre><script src=/fixture.js></script>'
    scene = (root / 'scripts/diagnostics/native_menu_scene.html').read_text(encoding='utf-8')
    owner = common.replace('<div id=root>', scene + '<div id=root>')
    popup_html = common.replace('<div id=root>', '<style>.readout{visibility:hidden}</style><div id=root>')
    contrast_html = b'''<meta charset=utf-8><title>White / black contrast card</title><body style="margin:0;background:white;color:black;font:14px system-ui"><div style="position:absolute;left:18px;bottom:18px;background:#ddd;color:#111;padding:12px;border-radius:8px">Separate background window<br><button onclick="document.body.style.background='white'">White</button> <button onclick="document.body.style.background='black'">Black</button> <button onclick="document.body.style.background='repeating-linear-gradient(90deg,black 0px 10px,white 10px 20px)'">Stripes</button></div><script>fetch('/ready/contrast',{method:'POST'})</script>'''
    events: list[dict] = []
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body, mime = {"/fixture.js": (js, "application/javascript"), "/style.css": (css, "text/css"),
                          "/owner.html": (owner.encode(), "text/html"),
                          "/contrast.html": (contrast_html,"text/html"),
                          "/view.html": (popup_html.encode(), "text/html")}.get(self.path, (b"", "text/plain"))
            self.send_response(200); self.send_header("Content-Type", mime); self.end_headers(); self.wfile.write(body)

        def do_POST(self):
            data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if self.path.startswith("/ready/"):
                (out / ("ready-" + self.path.split("/")[-1])).write_text("ready")
            elif self.path == "/report":
                report = json.loads(data)
                (out / f"{report['stage']}-{report['source']}.json").write_text(json.dumps(report, indent=2))
            elif self.path == "/select":
                with lock:
                    event = json.loads(data); event["timestamp"] = datetime.now().isoformat(); events.append(event)
                    (out / "selection.json").write_text(json.dumps(events, indent=2))
            elif self.path == "/dismiss":
                event = json.loads(data)
                event["timestamp"] = datetime.now().isoformat()
                (out / "dismiss.json").write_text(json.dumps(event, indent=2))
            elif self.path == "/command":
                command = data.decode().strip()
                if command in {'reopen', 'contained', 'composition-rounded', 'accent-rounded', 'accent-acrylic', 'quit'}:
                    # A request token lets repeated Reopen clicks act after repeated Escape.
                    (out / 'control.txt').write_text(command + '\n' + datetime.now().isoformat())
            self.send_response(204); self.end_headers()

    (out / "control.txt").write_text("composition-rounded")
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = dict(os.environ, WEBVIEW2_USER_DATA_FOLDER=str(out / "webview-profile"))
        with (out / "native.log").open("w", encoding="utf-8") as log:
            process = subprocess.Popen([str(exe), str(server.server_port), str(out), "independent" if args.independent else "owned", "contrast" if args.contrast else ""], env=env, stdout=log, stderr=subprocess.STDOUT)
            (out / "process.json").write_text(json.dumps({"pid":process.pid,"port":server.server_port,"executable":str(exe)}, indent=2))
            print(f"Synthetic probe PID {process.pid}; output {out}", flush=True)
            try:
                return process.wait(timeout=930)
            except subprocess.TimeoutExpired:
                (out / "control.txt").write_text("quit")
                try: return process.wait(timeout=10)
                except subprocess.TimeoutExpired: process.terminate(); return process.wait(timeout=10)
            finally:
                if process.poll() is None:
                    (out / "control.txt").write_text("quit")
                    try: process.wait(timeout=10)
                    except subprocess.TimeoutExpired: process.terminate(); process.wait(timeout=10)
                server.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
